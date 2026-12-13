import { useState } from 'react';
import { del, errMsg, get, post } from '../../api/client.js';
import CameraView from '../../components/camera/CameraView.jsx';
import useCamera from '../../components/camera/useCamera.js';
import { Alert, Card, Confirm, Loading } from '../../components/common/UI.jsx';
import { useToast } from '../../context/ToastContext.jsx';
import useApi from '../../hooks/useApi.js';
import { fmtDateTime } from '../../utils/format.js';

export default function FaceEnroll() {
  const toast = useToast();
  const { data: st, loading, error, reload } = useApi(() => get('/face/status'), []);
  const cam = useCamera();
  const [msg, setMsg] = useState('');
  const [err, setErr] = useState('');
  const [busy, setBusy] = useState(false);
  const [confirm, setConfirm] = useState(null);

  if (loading) return <Loading />;
  if (error) return <Alert>{error}</Alert>;

  const consent = async (granted) => {
    try { await post('/face/consent', { granted }); if (!granted) cam.stop(); toast.success(granted ? 'Consent recorded' : 'Consent withdrawn and face data deleted'); reload(); }
    catch (e) { toast.error(errMsg(e)); }
  };
  const enroll = async () => {
    setErr(''); setBusy(true);
    try {
      setMsg('Look at the camera and slowly move your head a little...');
      const frames = await cam.captureSequence(8, 400, (i, n) => setMsg(`Capturing ${i}/${n}... keep your face in the frame`));
      if (frames.length < 5) throw new Error('Camera did not provide enough frames. Try again.');
      const r = await post('/face/enroll', { frames, replace: st.enrolled });
      toast.success(r.message); setMsg(''); cam.stop(); reload();
    } catch (e) { setErr(errMsg(e) + (e.response?.data?.errors?.rejected_reasons ? ' (' + JSON.stringify(e.response.data.errors.rejected_reasons) + ')' : '')); setMsg(''); }
    finally { setBusy(false); }
  };
  const remove = async () => {
    try { await del('/face'); toast.success('Face data deleted'); reload(); } catch (e) { toast.error(errMsg(e)); }
    setConfirm(null);
  };

  return (
    <>
      <h1>Face enrollment</h1>
      <Card title="1. Consent">
        <p>{st.consent_text}</p>
        {st.consent_granted
          ? <div className="row"><Alert type="success">Consent given.</Alert><button className="btn" onClick={() => setConfirm('withdraw')}>Withdraw consent &amp; delete face data</button></div>
          : <button className="btn primary" onClick={() => consent(true)}>I understand and consent</button>}
      </Card>
      {st.consent_granted && (
        <Card title="2. Capture">
          {st.enrolled && <Alert type="info">Enrolled on {fmtDateTime(st.enrolled_at)} ({st.samples} samples). Capturing again will replace it.</Alert>}
          <Alert>{err || cam.error}</Alert>
          <div style={{ maxWidth: 480 }}><CameraView videoRef={cam.videoRef} active={cam.active} message={msg} /></div>
          <p className="muted">Tips: good front lighting, only you in the frame, no sunglasses or mask. Photos are never saved - only an encrypted numeric template.</p>
          <div className="row">
            {!cam.active ? <button className="btn primary" onClick={cam.start}>Start camera</button> : <>
              <button className="btn primary" disabled={busy} onClick={enroll}>{busy ? 'Working...' : st.enrolled ? 'Re-enroll' : 'Capture & enroll'}</button>
              <button className="btn" onClick={cam.stop}>Stop camera</button></>}
            {st.enrolled && <button className="btn danger" onClick={() => setConfirm('delete')}>Delete my face data</button>}
          </div>
        </Card>
      )}
      {confirm === 'delete' && <Confirm danger title="Delete face data" message="Your face template will be deleted. You can enroll again later." confirmLabel="Delete" onConfirm={remove} onCancel={() => setConfirm(null)} />}
      {confirm === 'withdraw' && <Confirm danger title="Withdraw consent" message="This deletes your face template. Face attendance will stop working for you; faculty can still mark you manually." confirmLabel="Withdraw" onConfirm={() => { consent(false); setConfirm(null); }} onCancel={() => setConfirm(null)} />}
    </>
  );
}
