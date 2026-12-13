import { useState } from 'react';
import { errMsg, get, post } from '../../api/client.js';
import DataTable from '../../components/common/DataTable.jsx';
import Field from '../../components/forms/Field.jsx';
import { Alert, Card, Modal, Tag } from '../../components/common/UI.jsx';
import { useToast } from '../../context/ToastContext.jsx';
import useApi from '../../hooks/useApi.js';
import { fmtDateTime } from '../../utils/format.js';

export default function FacultyRequests() {
  const toast = useToast();
  const [status, setStatus] = useState('pending');
  const [page, setPage] = useState(1);
  const { data, loading, error, reload } = useApi(() => get('/admin/faculty-requests', { status, page, per_page: 15 }), [status, page]);
  const [sel, setSel] = useState(null);
  const [remarks, setRemarks] = useState('');
  const decide = async (decision) => {
    try { await post(`/admin/faculty-requests/${sel.id}/review`, { status: decision, remarks }); toast.success(`Request ${decision}`); setSel(null); setRemarks(''); reload(); }
    catch (e) { toast.error(errMsg(e)); }
  };
  return (
    <>
      <h1>Faculty registration requests</h1>
      <Card actions={<select className="inp" value={status} onChange={(e) => { setStatus(e.target.value); setPage(1); }}><option value="pending">Pending</option><option value="approved">Approved</option><option value="rejected">Rejected</option><option value="">All</option></select>}>
        <Alert>{error}</Alert>
        <DataTable loading={loading} rows={data?.items} empty="No requests." pager={data && { page: data.page, pages: data.pages, total: data.total, onPage: setPage }}
          columns={[{ key: 'full_name', label: 'Name' }, { key: 'employee_id', label: 'Employee ID' }, { key: 'email', label: 'Email' }, { key: 'department', label: 'Department' },
            { key: 'created_at', label: 'Requested', render: (r) => fmtDateTime(r.created_at) }, { key: 'status', label: 'Status', render: (r) => <Tag value={r.status} /> },
            { key: 'a', label: '', render: (r) => r.status === 'pending' && <button className="btn sm primary" onClick={() => setSel(r)}>Review</button> }]} />
      </Card>
      {sel && <Modal title="Review request" onClose={() => setSel(null)}>
        <p><b>{sel.full_name}</b> · {sel.employee_id}<br />{sel.email} · {sel.department}</p>
        <p className="muted">Approve only after verifying this person is real staff. Approval creates an active faculty account.</p>
        <Field label="Remarks (optional)" name="remarks" value={remarks} onChange={(_, v) => setRemarks(v)} />
        <div className="row" style={{ justifyContent: 'flex-end' }}><button className="btn danger" onClick={() => decide('rejected')}>Reject</button><button className="btn primary" onClick={() => decide('approved')}>Approve</button></div>
      </Modal>}
    </>
  );
}
