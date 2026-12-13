import { useState } from 'react';
import { download, errMsg, get, put } from '../../api/client.js';
import DataTable from '../../components/common/DataTable.jsx';
import Field from '../../components/forms/Field.jsx';
import { Alert, Card, Modal, Tag } from '../../components/common/UI.jsx';
import { useAuth } from '../../context/AuthContext.jsx';
import { useToast } from '../../context/ToastContext.jsx';
import useApi from '../../hooks/useApi.js';

export default function Records() {
  const { user } = useAuth();
  const toast = useToast();
  const [flt, setFlt] = useState({ q: '', status: '', date_from: '', date_to: '', sort_by: 'date', order: 'desc' });
  const [page, setPage] = useState(1);
  const params = { ...flt, page, per_page: 15 };
  const { data, loading, error, reload } = useApi(() => get('/attendance', params), [JSON.stringify(params)]);
  const [edit, setEdit] = useState(null);
  const [f, setF] = useState({ status: 'present', reason: '' });
  const set = (k, v) => { setFlt({ ...flt, [k]: v }); setPage(1); };
  const staff = user.role !== 'student';

  const correct = async () => {
    try { await put(`/attendance/${edit.id}`, f); toast.success('Corrected'); setEdit(null); reload(); } catch (e) { toast.error(errMsg(e)); }
  };
  const cols = [{ key: 'session_date', label: 'Date' }, ...(staff ? [{ key: 'roll_number', label: 'Roll' }, { key: 'student_name', label: 'Student' }] : []),
    { key: 'class_name', label: 'Class' }, { key: 'subject_name', label: 'Subject' }, { key: 'status', label: 'Status', render: (r) => <Tag value={r.status} /> },
    { key: 'method', label: 'Method' }, { key: 'correction_reason', label: 'Note' },
    ...(staff ? [{ key: 'a', label: '', render: (r) => <button className="btn sm" onClick={() => { setEdit(r); setF({ status: r.status === 'present' ? 'absent' : 'present', reason: '' }); }}>Correct</button> }] : [])];
  return (
    <>
      <h1>{staff ? 'Attendance records' : 'My attendance'}</h1>
      <Card actions={<button className="btn" onClick={() => download('/reports-records.csv', flt, 'attendance-records.csv').catch((e) => toast.error(errMsg(e)))}>Export CSV</button>}>
        <div className="row" style={{ marginBottom: '.75rem' }}>
          {staff && <input className="inp" style={{ maxWidth: 220 }} placeholder="Search name / roll" value={flt.q} onChange={(e) => set('q', e.target.value)} />}
          <select className="inp" style={{ maxWidth: 150 }} value={flt.status} onChange={(e) => set('status', e.target.value)}><option value="">All status</option><option value="present">Present</option><option value="absent">Absent</option></select>
          <input className="inp" style={{ maxWidth: 160 }} type="date" value={flt.date_from} onChange={(e) => set('date_from', e.target.value)} aria-label="From date" />
          <input className="inp" style={{ maxWidth: 160 }} type="date" value={flt.date_to} onChange={(e) => set('date_to', e.target.value)} aria-label="To date" />
          <select className="inp" style={{ maxWidth: 170 }} value={`${flt.sort_by}:${flt.order}`} onChange={(e) => { const [s, o] = e.target.value.split(':'); setFlt({ ...flt, sort_by: s, order: o }); }}>
            <option value="date:desc">Newest first</option><option value="date:asc">Oldest first</option>{staff && <><option value="roll:asc">Roll no.</option><option value="name:asc">Student name</option></>}</select>
        </div>
        <Alert>{error}</Alert>
        <DataTable columns={cols} rows={data?.items} loading={loading} empty="No attendance records match." pager={data && { page: data.page, pages: data.pages, total: data.total, onPage: setPage }} />
      </Card>
      {edit && <Modal title={`Correct: ${edit.student_name} (${edit.session_date})`} onClose={() => setEdit(null)}>
        <Field label="New status" name="status" type="select" value={f.status} onChange={(k, v) => setF({ ...f, [k]: v })} options={[{ value: 'present', label: 'Present' }, { value: 'absent', label: 'Absent' }]} />
        <Field label="Reason (required)" name="reason" value={f.reason} onChange={(k, v) => setF({ ...f, [k]: v })} />
        <button className="btn primary" onClick={correct}>Save correction</button></Modal>}
    </>
  );
}
