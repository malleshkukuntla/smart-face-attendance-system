import { useState } from 'react';
import { Link } from 'react-router-dom';
import { errMsg, fieldErrors, get, post } from '../../api/client.js';
import { Alert } from '../../components/common/UI.jsx';
import Field from '../../components/forms/Field.jsx';
import useApi from '../../hooks/useApi.js';
import { isEmail, isPhone, passwordIssue } from '../../utils/validators.js';

export default function RegisterFaculty() {
  const { data: opts, error: optErr } = useApi(() => get('/public/options'), []);
  const [f, setF] = useState({ full_name: '', employee_id: '', email: '', phone: '', department_id: '', password: '', confirm_password: '' });
  const [errs, setErrs] = useState({});
  const [err, setErr] = useState('');
  const [done, setDone] = useState('');
  const [busy, setBusy] = useState(false);
  const set = (k, v) => setF((x) => ({ ...x, [k]: v }));

  const submit = async (ev) => {
    ev.preventDefault(); setErr('');
    const e = {};
    if (f.full_name.trim().length < 3) e.full_name = 'Enter your full name';
    if (!f.employee_id.trim()) e.employee_id = 'Required';
    if (!isEmail(f.email)) e.email = 'Enter a valid email';
    if (!isPhone(f.phone)) e.phone = 'Enter 10-15 digits';
    if (!f.department_id) e.department_id = 'Select a department';
    const p = passwordIssue(f.password); if (p) e.password = p;
    if (f.password !== f.confirm_password) e.confirm_password = 'Passwords do not match';
    setErrs(e);
    if (Object.keys(e).length) return;
    setBusy(true);
    try { const r = await post('/auth/faculty-request', f); setDone(r.message); }
    catch (ex) { setErrs(fieldErrors(ex)); setErr(errMsg(ex)); } finally { setBusy(false); }
  };

  if (done) return (
    <div className="auth"><div className="box"><h1>Request sent</h1><Alert type="success">{done}</Alert><Link to="/login">Back to sign in</Link></div></div>
  );
  return (
    <div className="auth"><form className="box wide" onSubmit={submit} noValidate>
      <h1>Faculty registration</h1>
      <Alert type="info">For security, faculty accounts are not active immediately. An administrator must approve your request before you can log in.</Alert>
      <Alert>{optErr || err}</Alert>
      <div className="two">
        <Field label="Full name" name="full_name" value={f.full_name} onChange={set} error={errs.full_name} />
        <Field label="Employee ID" name="employee_id" value={f.employee_id} onChange={set} error={errs.employee_id} />
        <Field label="Email" name="email" type="email" value={f.email} onChange={set} error={errs.email} />
        <Field label="Phone" name="phone" value={f.phone} onChange={set} error={errs.phone} />
        <Field label="Department" name="department_id" type="select" value={f.department_id} onChange={set} error={errs.department_id} options={(opts?.departments || []).map((d) => ({ value: d.id, label: d.name }))} />
        <span />
        <Field label="Password" name="password" type="password" value={f.password} onChange={set} error={errs.password} autoComplete="new-password" />
        <Field label="Confirm password" name="confirm_password" type="password" value={f.confirm_password} onChange={set} error={errs.confirm_password} autoComplete="new-password" />
      </div>
      <button className="btn primary" style={{ width: '100%' }} disabled={busy}>{busy ? 'Submitting...' : 'Request faculty account'}</button>
      <p style={{ textAlign: 'center' }}><Link to="/login">Sign in</Link> · <Link to="/register">Student registration</Link></p>
    </form></div>
  );
}
