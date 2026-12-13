"""Face detection / embedding / liveness / matching.

Models (OpenCV Zoo, ONNX, run on CPU via OpenCV only - no dlib required):
  * YuNet  - face detector with 5 landmarks
  * SFace  - 128-d face embedding (recommended cosine threshold ~0.363; we default to a stricter 0.45)
Download them with scripts/download_models.py. The code NEVER writes camera frames to disk.
"""
import base64
from collections import Counter
from dataclasses import dataclass
from math import ceil

import cv2
import numpy as np
from flask import current_app

from ..extensions import db
from ..models import (AttendanceSession, FaceEmbedding, Student, UnknownFaceAlert, User, utcnow)
from ..utils.crypto import decrypt_vec, encrypt_vec
from ..utils.helpers import ApiError, audit, get_float, get_int, notify
from . import attendance_service

MIN_FACE_PX = 80
MIN_SHARPNESS = 30.0
MIN_DETECT_SCORE = 0.85


@dataclass
class FrameResult:
    ok: bool
    reason: str = ""
    yaw: float = 0.0
    emb: np.ndarray = None
    sig: np.ndarray = None
    quality: float = 0.0


class FaceEngine:
    def __init__(self):
        self._det = None
        self._rec = None

    def _load(self):
        if self._det is not None:
            return
        import os
        det, rec = current_app.config["YUNET_MODEL_PATH"], current_app.config["SFACE_MODEL_PATH"]
        if not (os.path.exists(det) and os.path.exists(rec)):
            raise ApiError("Face models are missing. Run: python ..\\scripts\\download_models.py", 503)
        self._det = cv2.FaceDetectorYN.create(det, "", (320, 320), 0.8, 0.3, 5000)
        self._rec = cv2.FaceRecognizerSF.create(rec, "")

    @staticmethod
    def decode(b64):
        if not isinstance(b64, str) or not b64:
            raise ApiError("Invalid image data", 422)
        if "," in b64[:100]:
            b64 = b64.split(",", 1)[1]
        try:
            arr = np.frombuffer(base64.b64decode(b64, validate=False), np.uint8)
            img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        except Exception:
            img = None
        if img is None:
            raise ApiError("Invalid image data", 422)
        h, w = img.shape[:2]
        if max(h, w) > 1280:
            s = 1280 / max(h, w)
            img = cv2.resize(img, (int(w * s), int(h * s)))
        return img

    def analyze(self, b64):
        """Decode one frame -> single-face analysis. Overridden in tests (no models needed)."""
        self._load()
        img = self.decode(b64)
        h, w = img.shape[:2]
        self._det.setInputSize((w, h))
        _, faces = self._det.detect(img)
        if faces is None or len(faces) == 0:
            return FrameResult(False, "no_face")
        if len(faces) > 1:
            return FrameResult(False, "multiple_faces")
        f = faces[0]
        x, y, fw, fh = [int(v) for v in f[:4]]
        if f[14] < MIN_DETECT_SCORE:
            return FrameResult(False, "low_confidence")
        if fw < MIN_FACE_PX or fh < MIN_FACE_PX:
            return FrameResult(False, "face_too_small")
        if x < 0 or y < 0 or x + fw > w or y + fh > h:
            return FrameResult(False, "face_cut_off")
        crop = img[y:y + fh, x:x + fw]
        gray = cv2.cvtColor(crop, cv2.COLOR_BGR2GRAY)
        sharp = float(cv2.Laplacian(gray, cv2.CV_64F).var())
        if sharp < MIN_SHARPNESS:
            return FrameResult(False, "blurry")
        lm = f[4:14].reshape(5, 2)
        denom = abs(lm[1][0] - lm[0][0]) or 1e-6
        yaw = float((lm[2][0] - (lm[0][0] + lm[1][0]) / 2) / denom)
        aligned = self._rec.alignCrop(img, f)
        v = self._rec.feature(aligned).flatten().astype(np.float32)
        v = v / (np.linalg.norm(v) + 1e-9)
        sig = cv2.resize(gray, (24, 24)).astype(np.float32)
        return FrameResult(True, "", yaw, v, sig, float(f[14]))


engine = FaceEngine()


# ---------- gallery / matching ----------
def build_gallery(student_ids):
    rows = FaceEmbedding.query.filter(FaceEmbedding.student_id.in_(student_ids)).all()
    if not rows:
        return np.zeros((0, 128), np.float32), []
    return np.stack([decrypt_vec(r.embedding_enc) for r in rows]), [r.student_id for r in rows]


def identify(vec, gallery, owners):
    """Return [(student_id, best_cosine)] sorted high->low (best sample per student)."""
    if len(owners) == 0:
        return []
    scores = gallery @ vec
    best = {}
    for sid, sc in zip(owners, scores):
        best[sid] = max(best.get(sid, -1.0), float(sc))
    return sorted(best.items(), key=lambda kv: kv[1], reverse=True)


# ---------- enrollment ----------
def enroll(student, frames, replace=False):
    need = get_int("min_face_samples")
    if not isinstance(frames, list) or len(frames) < need or len(frames) > 15:
        raise ApiError(f"Send between {need} and 15 frames", 422)
    existing = FaceEmbedding.query.filter_by(student_id=student.id).count()
    if existing and not replace:
        raise ApiError("Face already enrolled. Use re-enrollment (replace) to overwrite.", 409)
    good, reasons = [], Counter()
    for fr in frames:
        r = engine.analyze(fr)
        if r.ok and abs(r.yaw) <= 0.35:
            good.append(r)
        else:
            reasons[r.reason or "not_frontal"] += 1
    if len(good) < need:
        raise ApiError("Not enough clear frontal face samples. Face the camera in good light, one person only.",
                       422, {"rejected_reasons": dict(reasons), "accepted": len(good), "needed": need})
    mean = np.mean([g.emb for g in good], axis=0)
    mean /= np.linalg.norm(mean) + 1e-9
    if min(float(g.emb @ mean) for g in good) < 0.5:
        raise ApiError("Samples do not look like the same person. Please retry.", 422)
    # Duplicate-face prevention (do not reveal whose face matched)
    others = [s.id for s in Student.query.filter(Student.id != student.id).all()]
    gal, owners = build_gallery(others)
    hit = identify(mean, gal, owners)
    if hit and hit[0][1] >= get_float("duplicate_face_threshold"):
        audit("face.enroll_rejected_duplicate", "student", student.id)
        db.session.commit()
        raise ApiError("This face appears to be enrolled already. Contact the administrator.", 409)
    FaceEmbedding.query.filter_by(student_id=student.id).delete()
    for g in good:
        db.session.add(FaceEmbedding(student_id=student.id, embedding_enc=encrypt_vec(g.emb), quality=g.quality))
    audit("face.re_enroll" if existing else "face.enroll", "student", student.id, {"samples": len(good)})
    db.session.commit()
    return len(good)


# ---------- live verification + attendance ----------
def verify_and_mark(session, frames, marked_by):
    if session.status != "active":
        raise ApiError("Attendance session is not active", 409)
    if not isinstance(frames, list) or not (5 <= len(frames) <= 12):
        raise ApiError("Send between 5 and 12 frames for liveness verification", 422)
    students = Student.query.filter_by(class_id=session.class_id).all()
    by_id = {s.id: s for s in students}
    gallery, owners = build_gallery(list(by_id))
    if len(owners) == 0:
        raise ApiError("No enrolled faces for this class yet", 409)

    results, reasons = [], Counter()
    for fr in frames:
        r = engine.analyze(fr)
        if r.ok:
            results.append(r)
        else:
            reasons[r.reason] += 1
    if reasons.get("multiple_faces"):
        return {"status": "rejected", "message": "More than one face in view. Verify one person at a time."}
    if len(results) < max(4, ceil(0.6 * len(frames))):
        return {"status": "low_quality", "message": "Face not clearly visible. Improve lighting and face the camera.",
                "reasons": dict(reasons)}

    # --- liveness: head-turn challenge + frame motion (NOT foolproof, see documentation/LIVENESS.md)
    yaws = [r.yaw for r in results]
    rng = max(yaws) - min(yaws)
    turned_both = min(yaws) <= -0.10 and max(yaws) >= 0.10
    diffs = [float(np.mean(np.abs(a.sig - b.sig))) for a, b in zip(results, results[1:])]
    moving = bool(diffs) and float(np.mean(diffs)) > 1.0
    if not (rng >= get_float("liveness_min_yaw_range") and turned_both and moving):
        return {"status": "liveness_failed",
                "message": "Liveness check failed. Slowly turn your head left then right while looking at the camera.",
                "yaw_range": round(rng, 3)}

    # --- identity: majority vote across frames
    thr, margin = get_float("recognition_threshold"), get_float("recognition_margin")
    votes, scores = Counter(), {}
    for r in results:
        ranked = identify(r.emb, gallery, owners)
        if not ranked or ranked[0][1] < thr:
            continue
        if len(ranked) > 1 and ranked[0][1] - ranked[1][1] < margin:
            continue
        votes[ranked[0][0]] += 1
        scores.setdefault(ranked[0][0], []).append(ranked[0][1])
    if not votes or votes.most_common(1)[0][1] < ceil(0.6 * len(results)):
        _unknown_alert(session, "No reliable match with enrolled students of this class")
        return {"status": "unknown", "message": "Unknown face - no reliable match. Attendance not marked."}
    sid = votes.most_common(1)[0][0]
    conf = round(float(np.mean(scores[sid])), 4)
    student = by_id[sid]
    rec, created = attendance_service.mark(session, sid, "present", "face", marked_by, confidence=conf)
    info = {"student_id": sid, "name": student.user.full_name, "roll_number": student.roll_number, "confidence": conf}
    if not created:
        db.session.commit()
        msg = "Attendance already marked for this session" if rec.status == "present" else \
            "An absent record already exists for this session; ask faculty to correct it"
        return {"status": "already_marked", "message": msg, "student": info}
    notify(student.user_id, "Attendance marked", f"You were marked present for {session.subject.name} on {session.session_date}.", "attendance")
    audit("attendance.face_mark", "attendance", rec.id, {"session": session.id, "student": sid})
    db.session.commit()
    return {"status": "marked", "message": "Attendance marked", "student": info}


def _unknown_alert(session, reason):
    last = (UnknownFaceAlert.query.filter_by(session_id=session.id).order_by(UnknownFaceAlert.id.desc()).first())
    if last and (utcnow() - last.created_at).total_seconds() < 15:
        return
    db.session.add(UnknownFaceAlert(session_id=session.id, reason=reason))
    notify(session.faculty.user_id, "Unknown face detected",
           f"Unrecognised face during {session.subject.name} session #{session.id}.", "alert")
    audit("attendance.unknown_face", "attendance_session", session.id)
    db.session.commit()
