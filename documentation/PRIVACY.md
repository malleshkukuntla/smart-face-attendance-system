# Privacy and data protection
- **Consent:** enrollment is refused (403) until the student grants consent; every grant/withdrawal is stored with text version, time and IP.
- **What is stored:** up to ~8 encrypted 128-d SFace templates per student (Fernet / `BIOMETRIC_KEY`). Camera frames are decoded in memory and discarded; nothing is written to disk. No API serialises templates.
- **Withdrawal/deletion:** withdrawing consent, `DELETE /face` (student) or admin deletion removes templates immediately. Retention: setting `face_retention_days` + `flask --app run purge-faces` or admin button.
- **Unknown faces:** only an alert row (session, time, reason) is saved - no image, no template.
- **Alternative:** manual attendance always works; declining consent never blocks attendance.
- **Audit:** logins, registration, faculty creation, enrollment/deletion, sessions, corrections, leave decisions, reports, settings, backups. The table rejects UPDATE/DELETE through the ORM (a DB admin with file access can still alter SQLite - limitation). Passwords/tokens are never logged.
- **Limitations:** the key lives in `.env` on the same machine; SQLite file is not encrypted; JWT is in localStorage; in-memory rate limiter resets on restart; no formal legal review (check your institution's biometric-data policy / applicable law before real deployment).
