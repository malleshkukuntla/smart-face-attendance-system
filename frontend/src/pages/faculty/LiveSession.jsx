import { useCallback, useEffect, useRef, useState } from 'react';
import { useParams } from 'react-router-dom';
import api, { errMsg, get, post } from '../../api/client.js';
import CameraView from '../../components/camera/CameraView.jsx';
import useCamera from '../../components/camera/useCamera.js';
import { Alert, Card, Confirm, Progress } from '../../components/common/UI.jsx';
import Field from '../../components/forms/Field.jsx';
import { useToast } from '../../context/ToastContext.jsx';
import useOnline from '../../hooks/useOnline.js';
import { fmtDateTime } from '../../utils/format.js';
import { enqueue, flushQueue, loadQueue } from '../../utils/offlineQueue.js';

export default function LiveSession() {
  const { id } = useParams();
  const toast = useToast();
  const online = useOnline();
  const cam = useCamera();
  const [live, setLive] = useState(null);
  const [conn, setConn] = useState('connecting');
  const [error, setError] = useState('');
  const [result, setResult] = useState(null);
  const [busy, setBusy] = useState(false);
  const [hint, setHint] = useState('');
  const [picked, setPicked] = useState({});
  const [reason, setReason] = useState('');
  const [pending, setPending] = useState(loadQueue().length);
  const [confirmStop, setConfirmStop] = useState(false);
  const seen = useRef(new Set());

  // Real-time updates by polling every 3 s. Reconnects automatically; rows are keyed by student id so repeats never duplicate.
  const poll = useCallback(async () => {
    try { const d = await get(`/sessions/${id}/live`); setLive(d); setConn('live'); setError(''); }
    catch (e) { setConn('reconnecting'); if (e.response) setError(errMsg(e)); }
  }, [id]);
  useEffect(() => { poll(); const t = setInterval(poll, 3000); return () => clearInterval(t); }, [poll]);

  const sync = useCallback(async () => {
    const r = await flushQueue((item) => api.post(`/sessions/${item.session_id}/manual`, { records: item.records, reason: item.reason }));
    setPending(loadQueue().length);
    if (r.sent) { toast.success(`${r.sent} offline change(s) synchronised`); poll(); }
    if (r.rejected) toast.error(`${r.rejected} offline change(s) were rejected by the server`);
  }, [poll, toast]);
  useEffect(() => { if (online && loadQueue().length) sync(); }, [online, sync]);

  const active = live?.session.status === 'active';

  const verify = async () => {
    setResult(null); setBusy(true);
    try {
      setHint('Slowly turn your head LEFT then RIGHT...');
      const frames = await cam.captureSequence(8, 350, (i, n) => setHint(`Turn head slowly left, then right... (${i}/${n})`));
      setHint('Verifying...');
      const r = await post(`/sessions/${id}/verify`, { frames });
      setResult(r.data);
      if (r.data.status === 'marked' && !seen.current.has(r.data.student.student_id)) { seen.current.add(r.data.student.student_id); toast.success(`${r.data.student.name} marked present`); }
      poll();
    } catch (e) { setResult({ status: 'error', message: errMsg(e), ...(e.response?.data?.data || {}) }); }
    finally { setBusy(false); setHint(''); }
  };

  const saveManual = async () => {
    const records = Object.entries(picked).map(([sid, status]) => ({ student_id: Number(sid), status }));
    if (!records.length) { toast.error('Select at least one student'); return; }
    const payload = { session_id: Number(id), records, reason };
    if (!online) { setPending(enqueue(payload)); toast.info('Offline: change queued and NOT saved yet. It will sync when you are back online.'); setPicked({}); return; }
    try { await post(`/sessions/${id}/manual`, { records, reason }); toast.success('Saved'); setPicked({}); setReason(''); poll(); }
    catch (e) {
      if (!e.response) { setPending(enqueue(payload)); toast.info('Network problem: change queued and NOT saved yet.'); setPicked({}); }
      else toast.error(errMsg(e));
    }
  };

  const stop = async () => {
    cam.stop(); setConfirmStop(false);
    try { await post(`/sessions/${id}/stop`); toast.success('Session closed'); poll(); } catch (e) { toast.error(errMsg(e)); }
  };

  if (!live) return <><Alert>{error}</Alert><p className="muted">Loading session...</p></>;
  const s = live.session;
  const toggle = (sid, status) => setPicked((p) => (p[sid] === status ? Object.fromEntries(Object.entries(p).filter(([k]) => k !== String(sid))) : { ...p, [sid]: status }));
  const tone = { marked: 'success', already_marked: 'info', unknown: 'warn', liveness_failed: 'warn', low_quality: 'warn', rejected: 'warn', error: 'error' }[result?.status] || 'info';

  return (
    <>
      <div className="row between"><div><h1>{s.subject_name} · {s.class_name}</h1><p className="muted">{s.session_date} · started {fmtDateTime(s.started_at)} · <b>{s.status}</b> · connection: {conn}</p></div>
        {active && <button className="btn danger" onClick={() => setConfirmStop(true)}>Stop session</button>}</div>
      <Alert>{error}</Alert>
      {!online && <Alert type="warn">You are offline. Face verification needs the server. Manual changes will be queued (not saved) until you reconnect.</Alert>}
      {pending > 0 && <Alert type="warn">{pending} manual change(s) are waiting to sync and are NOT saved yet. <button className="btn sm" onClick={sync} disabled={!online}>Sync now</button></Alert>}
      <div className="grid g4" style={{ marginBottom: '1rem' }}>
        <div className="stat"><div className="v">{live.total}</div><div className="l">Total students</div></div>
        <div className="stat good"><div className="v">{live.present_count}</div><div className="l">Present</div></div>
        <div className="stat bad"><div className="v">{live.absent_count}</div><div className="l">Not marked / absent</div></div>
        <div className="stat"><div className="v">{live.percentage}%</div><Progress value={live.percentage} /></div>
      </div>
      <div className="grid g2">
        {active && (
          <Card title="Face recognition">
            <CameraView videoRef={cam.videoRef} active={cam.active} message={hint} />
            <div className="row" style={{ margin: '.75rem 0' }}>
              {!cam.active ? <button className="btn primary" onClick={cam.start}>Start camera</button> : <>
                <button className="btn primary" onClick={verify} disabled={busy || !online}>{busy ? 'Verifying...' : 'Verify next student'}</button>
                <button className="btn" onClick={cam.stop}>Stop camera</button></>}
            </div>
            <Alert>{cam.error}</Alert>
            {result && <Alert type={tone}>
              <b>{result.status.replace('_', ' ')}</b>: {result.message}
              {result.student && <div>{result.student.name} · {result.student.roll_number} · match score {result.student.confidence}</div>}
            </Alert>}
            <p className="muted">One student at a time. Each verification requires a head turn (liveness). This is not foolproof - see documentation.</p>
          </Card>
        )}
        <Card title="Recently recognised">
          {live.recent.length ? live.recent.map((r) => <div key={r.student_id} className="row between" style={{ padding: '.3rem 0' }}><span>{r.name} <span className="muted">({r.roll_number})</span></span><span className="tag">{r.method}</span></div>) : <p className="muted">Nobody yet.</p>}
          <h3 style={{ marginTop: '1rem' }}>Unknown-face alerts</h3>
          {live.alerts.length ? live.alerts.map((a) => <div key={a.id} className="alert warn">{fmtDateTime(a.created_at)} - {a.reason}</div>) : <p className="muted">None.</p>}
        </Card>
      </div>
      <Card title="Manual attendance (works without camera)">
        <div className="grid g2">
          {[['Present', live.present], ['Not marked / absent', live.absent]].map(([label, rows]) => (
            <div key={label}><h3>{label} ({rows.length})</h3><div className="roster">
              {rows.map((r) => (
                <div key={r.student_id}><span>{r.roll_number} · {r.name}</span>
                  <span className="row">
                    <button className={`btn sm ${picked[r.student_id] === 'present' ? 'primary' : ''}`} onClick={() => toggle(r.student_id, 'present')}>P</button>
                    <button className={`btn sm ${picked[r.student_id] === 'absent' ? 'danger' : ''}`} onClick={() => toggle(r.student_id, 'absent')}>A</button></span></div>))}
            </div></div>))}
        </div>
        <Field label="Reason (required when changing an existing record)" name="reason" value={reason} onChange={(_, v) => setReason(v)} />
        <button className="btn primary" onClick={saveManual}>Save {Object.keys(picked).length} change(s)</button>
      </Card>
      {confirmStop && <Confirm title="Stop session" message="Stop this session and switch off the camera? Students not marked will count as absent." confirmLabel="Stop session" danger onConfirm={stop} onCancel={() => setConfirmStop(false)} />}
    </>
  );
}
