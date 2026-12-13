import { useState } from 'react';
import { errMsg, get, post, put } from '../../api/client.js';
import DataTable from '../../components/common/DataTable.jsx';
import Field from '../../components/forms/Field.jsx';
import { Alert, Card, Confirm } from '../../components/common/UI.jsx';
import { useToast } from '../../context/ToastContext.jsx';
import useApi from '../../hooks/useApi.js';

const LABELS = { min_attendance_percent: 'Minimum attendance %', recognition_threshold: 'Recognition threshold (cosine, 0.2-0.9)', recognition_margin: 'Recognition margin over runner-up',
  duplicate_face_threshold: 'Duplicate-face threshold', liveness_min_yaw_range: 'Liveness: required head-turn range', face_retention_days: 'Face data retention (days)',
  leave_policy: 'Leave policy (excuse / none)', min_face_samples: 'Minimum face samples at enrollment' };

export default function SystemPage() {
  const toast = useToast();
  const { data: settings, reload: rs } = useApi(() => get('/settings'), []);
  const { data: backups, reload: rb } = useApi(() => get('/admin/backups'), []);
  const [form, setForm] = useState(null);
  const [ann, setAnn] = useState({ title: '', message: '', role: '' });
  const [confirm, setConfirm] = useState(null);
  const vals = form || settings || {};
  const act = async (fn, ok) => { try { const r = await fn(); toast.success(ok || r.message); rb(); rs(); return r; } catch (e) { toast.error(errMsg(e)); } };

  return (
    <>
      <h1>System settings & backups</h1>
      <div className="grid g2">
        <Card title="Settings">
          {Object.keys(LABELS).map((k) => <Field key={k} label={LABELS[k]} name={k} value={vals[k]} onChange={(n, v) => setForm({ ...vals, [n]: v })} />)}
          <button className="btn primary" onClick={() => act(() => put('/settings', form || settings), 'Settings saved')}>Save settings</button>
        </Card>
        <div>
          <Card title="Announcement (in-app)">
            <Field label="Title" name="title" value={ann.title} onChange={(k, v) => setAnn({ ...ann, [k]: v })} />
            <Field label="Message" name="message" type="textarea" value={ann.message} onChange={(k, v) => setAnn({ ...ann, [k]: v })} />
            <Field label="Audience" name="role" type="select" value={ann.role} onChange={(k, v) => setAnn({ ...ann, [k]: v })} options={[{ value: 'student', label: 'Students' }, { value: 'faculty', label: 'Faculty' }, { value: 'admin', label: 'Admins' }]} />
            <button className="btn primary" onClick={() => act(() => post('/notifications/announcement', ann), 'Announcement sent')}>Send</button>
          </Card>
          <Card title="Biometric data retention">
            <p className="muted">Deletes face templates older than the retention period.</p>
            <button className="btn" onClick={() => act(() => post('/face/purge-expired'))}>Purge expired face data</button>
          </Card>
        </div>
      </div>
      <Card title="Database backups" actions={<button className="btn primary" onClick={() => act(() => post('/admin/backups'), 'Backup created')}>Create backup</button>}>
        <Alert type="info">SQLite databases only. After a restore, restart the backend and log in again.</Alert>
        <DataTable rows={(backups || []).map((b) => ({ ...b, id: b.filename }))} empty="No backups yet."
          columns={[{ key: 'filename', label: 'File' }, { key: 'size_kb', label: 'KB' }, { key: 'created', label: 'Created' },
            { key: 'a', label: '', render: (r) => <div className="row"><button className="btn sm" onClick={async () => { const x = await act(() => post('/admin/backups/validate', { filename: r.filename }), 'Checked'); if (x) toast[x.data.valid ? 'success' : 'error'](x.data.valid ? 'Backup is valid' : `Invalid: ${x.data.detail}`); }}>Validate</button>
              <button className="btn sm danger" onClick={() => setConfirm(r)}>Restore</button></div> }]} />
      </Card>
      {confirm && <Confirm danger title="Restore backup" message={`Replace the current database with ${confirm.filename}? A safety backup of the current state is made first.`} confirmLabel="Restore" onConfirm={async () => { await act(() => post('/admin/backups/restore', { filename: confirm.filename })); setConfirm(null); }} onCancel={() => setConfirm(null)} />}
    </>
  );
}
