import { useCallback, useEffect, useRef, useState } from 'react';

const wait = (ms) => new Promise((r) => setTimeout(r, ms));

/** Webcam hook. The stream is ALWAYS stopped on stop() and on unmount. Frames stay in memory only. */
export default function useCamera() {
  const videoRef = useRef(null);
  const streamRef = useRef(null);
  const [active, setActive] = useState(false);
  const [error, setError] = useState('');

  const stop = useCallback(() => {
    streamRef.current?.getTracks().forEach((t) => t.stop());
    streamRef.current = null;
    if (videoRef.current) videoRef.current.srcObject = null;
    setActive(false);
  }, []);

  const start = useCallback(async () => {
    setError('');
    if (!navigator.mediaDevices?.getUserMedia) { setError('This browser cannot access the camera (use Chrome or Edge on localhost or HTTPS).'); return false; }
    try {
      const s = await navigator.mediaDevices.getUserMedia({ video: { width: { ideal: 640 }, height: { ideal: 480 }, facingMode: 'user' }, audio: false });
      streamRef.current = s;
      videoRef.current.srcObject = s;
      await videoRef.current.play();
      setActive(true);
      return true;
    } catch (e) {
      setError(e.name === 'NotAllowedError' ? 'Camera permission was denied. Allow it in the browser address bar and try again.'
        : e.name === 'NotFoundError' ? 'No camera was found on this device.' : `Camera error: ${e.message}`);
      return false;
    }
  }, []);

  useEffect(() => stop, [stop]);

  const capture = useCallback(() => {
    const v = videoRef.current;
    if (!v || !v.videoWidth) return null;
    const c = document.createElement('canvas');
    c.width = v.videoWidth; c.height = v.videoHeight;
    c.getContext('2d').drawImage(v, 0, 0);       // raw (un-mirrored) frame, the preview is only mirrored by CSS
    return c.toDataURL('image/jpeg', 0.85);
  }, []);

  const captureSequence = useCallback(async (count, intervalMs, onProgress) => {
    const frames = [];
    for (let i = 0; i < count; i += 1) {
      const f = capture();
      if (f) frames.push(f);
      onProgress?.(i + 1, count);
      await wait(intervalMs);
    }
    return frames;
  }, [capture]);

  return { videoRef, active, error, start, stop, capture, captureSequence };
}
