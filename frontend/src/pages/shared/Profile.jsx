import { useState } from 'react';
import { errMsg, fieldErrors, get, post, put } from '../../api/client.js';
import DataTable from '../../components/common/DataTable.jsx';
import Field from '../../components/forms/Field.jsx';
import { Alert, Card } from '../../components/common/UI.jsx';
import { useAuth } from '../../context/AuthContext.jsx';
import { useToast } from '../../context/ToastContext.jsx';
import useApi from '../../hooks/useApi.js';
import { fmtDateTime } from '../../utils/format.js';
import { isPhone, passwordIssue } from '../../utils/validators.js';

export default function Profile() {
  const { user, refresh } = useAuth();
  const toast = useToast();
  const [p, setP] = useState({ full_name: user.full_name, phone: user.phone || '' });
  const [pw, setPw] = useState({ current_password: '', new_password: '', confirm: '' });
  const [errs, setErrs] = useState({});
  const { data: activity } = useApi(() => get('/profile/activity'), []);

  const saveProfile = async (e) => {
    e.preventDefault();
    if (!isPhone(p.phone)) { setErrs({ phone: 'Enter 10-15 digits' }); return; }
    try { await put('/profile', p); await refresh(); setErrs({}); toast.success('Profile updated'); } catch (ex) { setErrs(fieldErrors(ex)); toast.error(errMsg(ex)); }
  };
  const changePw = async (e) => {
    e.preventDefault();
    const issue = passwordIssue(pw.new_password);
    if (issue || pw.new_password !== pw.confirm) { setErrs({ new_password: issue, confirm: pw.new_password !== pw.confirm ? 'Passwords do not match' : '' }); return; }
    try { await post('/auth/change-password', { current_password: pw.current_password, new_password: pw.new_password }); setPw({ current_password: '', new_password: '', confirm: '' }); setErrs({}); toast.success('Password changed'); }
    catch (ex) { setErrs(fieldErrors(ex)); toast.error(errMsg(ex)); }
  };
  const row = (k, v) => v && <div className="row between" style={{ padding: '.3rem 0', borderBottom: '1px solid var(--line)' }}><span className="muted">{k}</span><span>{v}</span></div>;
  return (
    <>
      <h1>My profile</h1>
      <div className="grid g2">
        <Card title="Account">
          {row('Email', user.email)}{row('Role', user.role)}{row('Roll number', user.roll_number)}{row('Employee ID', user.employee_id)}{row('Department', user.department)}{row('Class', user.class_name)}{row('Last login', fmtDateTime(user.last_login_at))}
        </Card>
        <Card title="Edit profile"><form onSubmit={saveProfile}>
          <Field label="Full name" name="full_name" value={p.full_name} onChange={(k, v) => setP({ ...p, [k]: v })} error={errs.full_name} />
          <Field label="Phone" name="phone" value={p.phone} onChange={(k, v) => setP({ ...p, [k]: v })} error={errs.phone} />
          <button className="btn primary">Save</button></form></Card>
        <Card title="Change password"><form onSubmit={changePw}>
          <Field label="Current password" name="current_password" type="password" value={pw.current_password} onChange={(k, v) => setPw({ ...pw, [k]: v })} error={errs.current_password} />
          <Field label="New password" name="new_password" type="password" value={pw.new_password} onChange={(k, v) => setPw({ ...pw, [k]: v })} error={errs.new_password} />
          <Field label="Confirm new password" name="confirm" type="password" value={pw.confirm} onChange={(k, v) => setPw({ ...pw, [k]: v })} error={errs.confirm} />
          <button className="btn primary">Change password</button></form></Card>
        <Card title="Recent activity"><DataTable columns={[{ key: 'action', label: 'Action' }, { key: 'created_at', label: 'When', render: (r) => fmtDateTime(r.created_at) }]} rows={(activity || []).map((a, i) => ({ ...a, id: i }))} empty="No activity." /></Card>
      </div>
    </>
  );
}
