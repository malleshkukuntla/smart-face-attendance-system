import { useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { errMsg, fieldErrors, post } from '../../api/client.js';
import { Alert } from '../../components/common/UI.jsx';
import Field from '../../components/forms/Field.jsx';
import { isEmail, passwordIssue } from '../../utils/validators.js';

export function ForgotPassword() {
  const [email, setEmail] = useState('');
  const [msg, setMsg] = useState('');
  const [err, setErr] = useState('');
  const submit = async (e) => {
    e.preventDefault(); setErr(''); setMsg('');
    if (!isEmail(email)) { setErr('Enter a valid email'); return; }
    try { const r = await post('/auth/forgot-password', { email }); setMsg(r.message); } catch (ex) { setErr(errMsg(ex)); }
  };
  return (
    <div className="auth"><form className="box" onSubmit={submit} noValidate>
      <h1>Forgot password</h1><Alert>{err}</Alert><Alert type="info">{msg}</Alert>
      <Field label="Registered email" name="email" type="email" value={email} onChange={(_, v) => setEmail(v)} />
      <button className="btn primary" style={{ width: '100%' }}>Send reset instructions</button>
      <p style={{ textAlign: 'center' }}><Link to="/login">Back to sign in</Link></p>
    </form></div>
  );
}

export function ResetPassword() {
  const [params] = useSearchParams();
  const nav = useNavigate();
  const [f, setF] = useState({ token: params.get('token') || '', new_password: '', confirm: '' });
  const [err, setErr] = useState('');
  const [errs, setErrs] = useState({});
  const submit = async (e) => {
    e.preventDefault(); setErr('');
    const p = passwordIssue(f.new_password);
    if (p || f.new_password !== f.confirm) { setErrs({ new_password: p, confirm: f.new_password !== f.confirm ? 'Passwords do not match' : '' }); return; }
    try { await post('/auth/reset-password', { token: f.token, new_password: f.new_password }); nav('/login'); }
    catch (ex) { setErr(errMsg(ex)); setErrs(fieldErrors(ex)); }
  };
  return (
    <div className="auth"><form className="box" onSubmit={submit} noValidate>
      <h1>Reset password</h1><Alert>{err}</Alert>
      <Field label="Reset token" name="token" value={f.token} onChange={(k, v) => setF({ ...f, [k]: v })} />
      <Field label="New password" name="new_password" type="password" value={f.new_password} onChange={(k, v) => setF({ ...f, [k]: v })} error={errs.new_password} />
      <Field label="Confirm password" name="confirm" type="password" value={f.confirm} onChange={(k, v) => setF({ ...f, [k]: v })} error={errs.confirm} />
      <button className="btn primary" style={{ width: '100%' }}>Update password</button>
    </form></div>
  );
}
