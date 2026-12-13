// Queue for MANUAL attendance changes made while offline. Face verification is never queued
// (it needs the server). The server's unique (session, student) constraint makes replays safe.
const KEY = 'manual_attendance_queue_v1';

export const loadQueue = (storage = localStorage) => {
  try { return JSON.parse(storage.getItem(KEY) || '[]'); } catch { return []; }
};
const save = (q, storage) => storage.setItem(KEY, JSON.stringify(q));

export function enqueue(item, storage = localStorage) {
  const q = loadQueue(storage);
  q.push({ ...item, queued_at: Date.now() });
  save(q, storage);
  return q.length;
}

// sendFn(item) must throw an axios-style error on failure.
export async function flushQueue(sendFn, storage = localStorage) {
  const remaining = [];
  const rejected = [];
  let sent = 0;
  for (const item of loadQueue(storage)) {
    try {
      await sendFn(item);
      sent += 1;
    } catch (e) {
      const status = e.response?.status;
      const permanent = status && status >= 400 && status < 500 && ![401, 408, 429].includes(status);
      (permanent ? rejected : remaining).push(item);
    }
  }
  save(remaining, storage);
  return { sent, remaining: remaining.length, rejected: rejected.length };
}
