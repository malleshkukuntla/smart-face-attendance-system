import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { errMsg, get, post } from '../../api/client.js';
import DataTable from '../../components/common/DataTable.jsx';
import Field from '../../components/forms/Field.jsx';
import { Alert, Card, Tag } from '../../components/common/UI.jsx';
import { useAuth } from '../../context/AuthContext.jsx';
import { useToast } from '../../context/ToastContext.jsx';
import useApi from '../../hooks/useApi.js';
import { fmtDate } from '../../utils/format.js';

export default function Sessions() {
  const nav = useNavigate();
  const toast = useToast();
  const { user } = useAuth();
  const [page, setPage] = useState(1);
  const { data: assigns } = useApi(() => get('/my-assignments'), []);
  const { data: list, loading, reload } = useApi(() => get('/sessions', { page, per_page: 10 }), [page]);
  const [sel, setSel] = useState('');
  const [err, setErr] = useState('');
  const start = async () => {
    setErr('');
    const a = assigns.find((x) => String(x.id) === String(sel));
    if (!a) { setErr('Choose a class and subject first'); return; }
    try {
      const r = await post('/sessions', { class_id: a.class_id, subject_id: a.subject_id, faculty_id: a.faculty_id });
      nav(`/faculty/sessions/${r.data.id}`);
    } catch (e) {
      const existing = e.response?.data?.errors?.session_id;
      if (existing) nav(`/faculty/sessions/${existing}`); else { setErr(errMsg(e)); toast.error(errMsg(e)); }
    }
  };
  return (
    <>
      <h1>Attendance sessions</h1>
      <Card title="Start a session">
        <Alert>{err}</Alert>
        {user.role === 'admin' && <p className="muted">Admin: the session is started for the assigned faculty member of the chosen row.</p>}
        <div className="row">
          <div style={{ minWidth: 280 }}><Field label="Class - subject" name="a" type="select" value={sel} onChange={(_, v) => setSel(v)}
            options={(assigns || []).map((a) => ({ value: a.id, label: `${a.class_name} - ${a.subject_name}${user.role === 'admin' ? ` (${a.faculty_name})` : ''}` }))} /></div>
          <button className="btn primary" onClick={start} disabled={!assigns?.length}>Start session</button>
        </div>
        {assigns && !assigns.length && <p className="muted">You have no class assignments yet.</p>}
      </Card>
      <Card title="History">
        <DataTable loading={loading} rows={list?.items} empty="No sessions yet."
          pager={list && { page: list.page, pages: list.pages, total: list.total, onPage: setPage }}
          columns={[{ key: 'session_date', label: 'Date', render: (r) => fmtDate(r.session_date) }, { key: 'class_name', label: 'Class' }, { key: 'subject_name', label: 'Subject' },
            { key: 'present_count', label: 'Present', render: (r) => `${r.present_count}/${r.total_students}` }, { key: 'status', label: 'Status', render: (r) => <Tag value={r.status} /> },
            { key: 'open', label: '', render: (r) => <Link className="btn sm" to={`/faculty/sessions/${r.id}`}>Open</Link> }]} />
        <button className="btn sm" style={{ marginTop: '.5rem' }} onClick={reload}>Refresh</button>
      </Card>
    </>
  );
}
