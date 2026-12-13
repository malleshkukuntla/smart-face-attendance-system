import { useState } from 'react';
import { del, errMsg, fieldErrors, get, post, put } from '../../api/client.js';
import DataTable from '../../components/common/DataTable.jsx';
import Field from '../../components/forms/Field.jsx';
import { Alert, Card, Confirm, Modal } from '../../components/common/UI.jsx';
import { useToast } from '../../context/ToastContext.jsx';
import useApi from '../../hooks/useApi.js';

export default function Users() {
  const toast = useToast();
  const [tab, setTab] = useState('students');
  const [q, setQ] = useState('');
  const [page, setPage] = useState(1);
  const { data: opts } = useApi(() => get('/public/options'), []);
  const { data, loading, error, reload } = useApi(() => get(`/admin/${tab}`, { q, page, per_page: 15 }), [tab, q, page]);
  const [edit, setEdit] = useState(null);
  const [form, setForm] = useState({});
  const [errs, setErrs] = useState({});
  const [tok, setTok] = useState(null);
  const [confirm, setConfirm] = useState(null);
  const set = (k, v) => setForm((f) => ({ ...f, [k]: v }));
  const deptOpts = (opts?.departments || []).map((d) => ({ value: d.id, label: d.name }));

  const toggle = async (r) => { try { await post(`/admin/users/${r.user_id}/active`, { is_active: !r.is_active }); reload(); } catch (e) { toast.error(errMsg(e)); } };
  const resetLink = async (r) => { try { const res = await post(`/admin/users/${r.user_id}/reset-link`); setTok(res.data); } catch (e) { toast.error(errMsg(e)); } };
  const save = async (e) => {
    e.preventDefault(); setErrs({});
    try {
      if (edit.id) await put(`/admin/${tab}/${edit.id}`, form); else await post('/admin/faculty', form);
      toast.success('Saved'); setEdit(null); reload();
    } catch (ex) { setErrs(fieldErrors(ex)); toast.error(errMsg(ex)); }
  };
  const wipeFace = async () => { try { await del(`/face/student/${confirm.id}`); toast.success('Face data deleted'); } catch (e) { toast.error(errMsg(e)); } setConfirm(null); };

  const cols = [{ key: 'full_name', label: 'Name' }, { key: 'email', label: 'Email' },
    tab === 'students' ? { key: 'roll_number', label: 'Roll' } : { key: 'employee_id', label: 'Employee ID' },
    { key: 'department', label: 'Department' }, ...(tab === 'students' ? [{ key: 'class_name', label: 'Class' }] : []),
    { key: 'is_active', label: 'Status', render: (r) => (r.is_active ? 'Active' : 'Deactivated') },
    { key: 'a', label: '', render: (r) => (
      <div className="row">
        <button className="btn sm" onClick={() => { setEdit(r); setForm({ ...r }); setErrs({}); }}>Edit</button>
        <button className="btn sm" onClick={() => toggle(r)}>{r.is_active ? 'Deactivate' : 'Activate'}</button>
        <button className="btn sm" onClick={() => resetLink(r)}>Reset link</button>
        {tab === 'students' && <button className="btn sm danger" onClick={() => setConfirm(r)}>Delete face data</button>}
      </div>) }];

  return (
    <>
      <h1>Users</h1>
      <div className="tabs">{['students', 'faculty'].map((t) => <button key={t} className={tab === t ? 'on' : ''} onClick={() => { setTab(t); setPage(1); }}>{t[0].toUpperCase() + t.slice(1)}</button>)}</div>
      <Card actions={<>{tab === 'faculty' && <button className="btn primary" onClick={() => { setEdit({}); setForm({}); setErrs({}); }}>+ New faculty</button>}</>}>
        <input className="inp" placeholder="Search name, roll / employee id, email" value={q} onChange={(e) => { setQ(e.target.value); setPage(1); }} style={{ maxWidth: 380, marginBottom: '.75rem' }} />
        <Alert>{error}</Alert>
        <DataTable columns={cols} rows={data?.items || data} loading={loading} empty="No users found." pager={data?.items && { page: data.page, pages: data.pages, total: data.total, onPage: setPage }} />
      </Card>
      {edit && (
        <Modal title={edit.id ? 'Edit user' : 'New faculty account'} onClose={() => setEdit(null)}>
          <form onSubmit={save}>
            <Field label="Full name" name="full_name" value={form.full_name} onChange={set} error={errs.full_name} />
            {!edit.id && <><Field label="Email" name="email" type="email" value={form.email} onChange={set} error={errs.email} />
              <Field label="Employee ID" name="employee_id" value={form.employee_id} onChange={set} error={errs.employee_id} />
              <Field label="Initial password" name="password" type="password" value={form.password} onChange={set} error={errs.password} /></>}
            {tab === 'students' && edit.id && <><Field label="Roll number" name="roll_number" value={form.roll_number} onChange={set} error={errs.roll_number} />
              <Field label="Class" name="class_id" type="select" value={form.class_id} onChange={set} options={(opts?.classes || []).map((c) => ({ value: c.id, label: c.name }))} /></>}
            <Field label="Phone" name="phone" value={form.phone} onChange={set} error={errs.phone} />
            <Field label="Department" name="department_id" type="select" value={form.department_id} onChange={set} options={deptOpts} error={errs.department_id} />
            <div className="row" style={{ justifyContent: 'flex-end' }}><button type="button" className="btn" onClick={() => setEdit(null)}>Cancel</button><button className="btn primary">Save</button></div>
          </form>
        </Modal>
      )}
      {tok && <Modal title="One-time reset token" onClose={() => setTok(null)}><p>Give this to the user (valid {tok.expires_in_minutes} min, single use). They open <b>/reset-password</b> and paste it.</p><textarea className="inp" readOnly rows={3} value={tok.token} onFocus={(e) => e.target.select()} /></Modal>}
      {confirm && <Confirm danger title="Delete face data" message={`Delete the face template of ${confirm.full_name}? They can re-enroll.`} confirmLabel="Delete" onConfirm={wipeFace} onCancel={() => setConfirm(null)} />}
    </>
  );
}
