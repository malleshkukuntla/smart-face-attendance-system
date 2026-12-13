"""Downloads the two OpenCV Zoo ONNX models used for face detection and recognition.
Usage (from the backend folder, venv active):   python ..\scripts\download_models.py
Requires internet once. Models are Apache-2.0 licensed (OpenCV Zoo)."""
import sys
import urllib.request
from pathlib import Path

TARGET = Path(__file__).resolve().parent.parent / "backend" / "models_onnx"
FILES = {
    "face_detection_yunet_2023mar.onnx": "https://github.com/opencv/opencv_zoo/raw/main/models/face_detection_yunet/face_detection_yunet_2023mar.onnx",
    "face_recognition_sface_2021dec.onnx": "https://github.com/opencv/opencv_zoo/raw/main/models/face_recognition_sface/face_recognition_sface_2021dec.onnx",
}

TARGET.mkdir(parents=True, exist_ok=True)
for name, url in FILES.items():
    dest = TARGET / name
    if dest.exists() and dest.stat().st_size > 100_000:
        print(f"[skip] {name} already present")
        continue
    print(f"[download] {name} ...")
    try:
        urllib.request.urlretrieve(url, dest)
    except Exception as exc:
        print(f"FAILED: {exc}\nDownload it manually from:\n  {url}\nand save it as:\n  {dest}")
        sys.exit(1)
    print(f"[ok] {dest} ({dest.stat().st_size // 1024} KB)")
print("Done.")
