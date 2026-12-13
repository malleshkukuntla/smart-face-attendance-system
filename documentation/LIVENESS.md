# Recognition and liveness: what is implemented and what is not
**Recognition:** YuNet finds exactly one face per frame; SFace embeds it; cosine similarity to enrolled templates of students **in the session's class only**. A frame votes for a student if best score >= `recognition_threshold` (default 0.45; the SFace authors suggest 0.363) AND beats the runner-up by `recognition_margin`. At least 60% of the frames must vote for the same student.

**Liveness (active challenge):** the client sends 5-12 frames while the student turns the head left then right. The server computes a yaw proxy from YuNet landmarks (nose offset / eye distance) and requires: yaw range >= `liveness_min_yaw_range`, frames on both sides of centre, and measurable frame-to-frame change. Identical repeated frames or a still photo fail.

**What it does NOT stop:** a pre-recorded or live-streamed video of the person turning their head, a 3-D mask, or a photo that is physically rotated convincingly. Blink detection is not used and would not be sufficient either. No texture/depth/IR anti-spoofing model is included. Treat as a deterrent; for high-stakes use add a trained passive anti-spoofing model or hardware depth camera.

**Accuracy:** not measured. Thresholds are defaults, not validated numbers. Measure false-accept/false-reject on your own class using the procedure in `TESTING.md` before trusting results.
