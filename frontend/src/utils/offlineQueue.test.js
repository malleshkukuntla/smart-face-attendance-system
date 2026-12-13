import { describe, expect, it } from 'vitest';
import { enqueue, flushQueue, loadQueue } from './offlineQueue.js';

const memory = () => {
  const m = {};
  return { getItem: (k) => (k in m ? m[k] : null), setItem: (k, v) => { m[k] = v; } };
};

describe('offline queue', () => {
  it('keeps items until they are really sent', async () => {
    const s = memory();
    enqueue({ session_id: 1, records: [] }, s);
    expect(loadQueue(s)).toHaveLength(1);
    const offline = await flushQueue(async () => { throw new Error('network'); }, s);
    expect(offline).toEqual({ sent: 0, remaining: 1, rejected: 0 });
    const ok = await flushQueue(async () => {}, s);
    expect(ok).toEqual({ sent: 1, remaining: 0, rejected: 0 });
    expect(loadQueue(s)).toHaveLength(0);
  });
  it('drops permanently rejected items but reports them', async () => {
    const s = memory();
    enqueue({ session_id: 2 }, s);
    const r = await flushQueue(async () => { const e = new Error('bad'); e.response = { status: 422 }; throw e; }, s);
    expect(r).toEqual({ sent: 0, remaining: 0, rejected: 1 });
  });
});
