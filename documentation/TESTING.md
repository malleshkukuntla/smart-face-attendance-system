# Testing
## Automated (no camera)
`cd backend; pytest -v` covers: registration, duplicates, password rules, login failures, role permissions, protected routes, logout revocation, deactivation, password reset, session rules, manual attendance, duplicate prevention (API + DB constraint), corrections, face workflow **with a fake image-analysis step** (consent, enrol, duplicate face, liveness pass/fail, unknown, already-marked), percentages, holidays, leave policy, reports (CSV/PDF), timetable conflicts, backup/validate/restore, audit append-only, settings, notifications, error handling.
`cd frontend; npm test` covers validators and the offline queue. `npm run build` verifies the bundle.
These tests do **not** test real face recognition. **Results are not included because the author could not run them in the build environment.**
## Manual camera tests (record your own numbers)
1. Enrol 5+ students. 2. For each, verify 10 times in normal light -> count correct / unknown / wrong-person (false accept). 3. Verify non-enrolled friends 10 times each -> must be `unknown`. 4. Dim light, glasses, side light. 5. Spoof attempts: printed photo, phone photo, phone video of the student turning; record which are accepted. 6. Two people in frame -> must be rejected. 7. Stop session -> camera light must go off. 8. Unplug network during manual save -> change shows as queued (not saved), then syncs.
Tune `recognition_threshold` using your false-accept/false-reject counts. Full checklist: `testing/manual-test-checklist.md`.
