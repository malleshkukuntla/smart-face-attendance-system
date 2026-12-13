import { useState } from 'react';
import { errMsg, fieldErrors, get, post, put } from '../../api/client.js';
import DataTable from '../../components/common/DataTable.jsx';
import Field from '../../components/forms/Field.jsx';
import { Alert, Card, Modal, Tag } from '../../components/common/UI.jsx';
import { useAuth } from '../../context/AuthContext.jsx';
import { useToast } from '../../context/ToastContext.jsx';
import useApi from '../../hooks/useApi.js';

export default function Leaves() {
  const { user } = useAuth();
  const toast = useToast();
  const [page, setPage] = useState(1);
  const [status, setStatus] = useState('');
  const { data, loading, error, reload } = useApi(() => get('/leaves', { page, per_page: 10, status }), [page, status]);
  const [f, setF] = useState({ start_date: '', end_date: '', reason: '' });
  const [errs, setErrs] = useState({});
  const [review, setReview] = useState(null);
  const [remarks, setRemarks] = useState('');

  const submit = async (e) => {
    e.preventDefault(); setErrs({});
    try { await post('/leaves', f); toast.success('Leave request submitted'); setF({ start_date: '', end_date: '', reason: '' }); reload(); }
    catch (ex) { setErrs(fieldErrors(ex)); toast.error(errMsg(ex)); }
  };
  const decide = async (decision) => {
    try { await put(`/leaves/${review.id}/review`, { status: decision, remarks }); toast.success(`Leave ${decision}`); setReview(null); setRemarks(''); reload(); }
    catch (ex) { toast.error(errMsg(ex)); }
  };
  const cols = [...(user.role !== 'student' ? [{ key: 'student_name', label: 'Student' }, { key: 'roll_number', label: 'Roll' }] : []),
    { key: 'start_date', label: 'From' }, { key: 'end_date', label: 'To' }, { key: 'reason', label: 'Reason', render: (r) => <span style={{ whiteSpace: 'normal' }}>{r.reason}</span> },
    { key: 'status', label: 'Status', render: (r) => <Tag value={r.status} /> }, { key: 'remarks', label: 'Remarks' },
    ...(user.role !== 'student' ? [{ key: 'a', label: '', render: (r) => r.status === 'pending' && <button className="btn sm primary" onClick={() => setReview(r)}>Review</button> }] : [])];
  return (
    <>
      <h1>Leave requests</h1>
      {user.role === 'student' && (
        <Card title="New request"><form onSubmit={submit}>
          <div className="two"><Field label="From" name="start_date" type="date" value={f.start_date} onChange={(k, v) => setF({ ...f, [k]: v })} error={errs.start_date} />
            <Field label="To" name="end_date" type="date" value={f.end_date} onChange={(k, v) => setF({ ...f, [k]: v })} error={errs.end_date} /></div>
          <Field label="Reason" name="reason" type="textarea" value={f.reason} onChange={(k, v) => setF({ ...f, [k]: v })} error={errs.reason} />
          <button className="btn primary">Submit</button></form></Card>)}
      <Card title={user.role === 'student' ? 'My requests' : 'Requests'} actions={<select className="inp" value={status} onChange={(e) => { setStatus(e.target.value); setPage(1); }}><option value="">All</option><option value="pending">Pending</option><option value="approved">Approved</option><option value="rejected">Rejected</option></select>}>
        <Alert>{error}</Alert>
        <DataTable columns={cols} rows={data?.items} loading={loading} empty="No leave requests." pager={data && { page: data.page, pages: data.pages, total: data.total, onPage: setPage }} />
      </Card>
      {review && <Modal title="Review leave" onClose={() => setReview(null)}>
        <p><b>{review.student_name}</b> · {review.start_date} to {review.end_date}</p><p>{review.reason}</p>
        <Field label="Remarks" name="remarks" value={remarks} onChange={(_, v) => setRemarks(v)} />
        <p className="muted">Approved leave is handled according to the system leave policy (default: leave days are excluded from the attendance percentage). Attendance rows are never changed.</p>
        <div className="row" style={{ justifyContent: 'flex-end' }}><button className="btn danger" onClick={() => decide('rejected')}>Reject</button><button className="btn primary" onClick={() => decide('approved')}>Approve</button></div></Modal>}
    </>
  );
}
