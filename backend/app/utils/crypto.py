import base64
import hashlib

import numpy as np
from cryptography.fernet import Fernet
from flask import current_app


def _fernet():
    key = current_app.config.get("BIOMETRIC_KEY")
    if not key:  # dev fallback: derive from SECRET_KEY. Set BIOMETRIC_KEY in real deployments.
        key = base64.urlsafe_b64encode(hashlib.sha256(current_app.config["SECRET_KEY"].encode()).digest()).decode()
    return Fernet(key.encode() if isinstance(key, str) else key)


def encrypt_vec(vec):
    return _fernet().encrypt(np.asarray(vec, dtype=np.float32).tobytes())


def decrypt_vec(blob):
    return np.frombuffer(_fernet().decrypt(blob), dtype=np.float32)


def hash_token(raw):
    return hashlib.sha256(raw.encode()).hexdigest()
