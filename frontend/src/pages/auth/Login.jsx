import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { errMsg } from '../../api/client.js';
import Field from '../../components/forms/Field.jsx';
import { Alert } from '../../components/common/UI.jsx';
import { useAuth } from '../../context/AuthContext.jsx';
import { homeFor } from '../../routes/ProtectedRoute.jsx';

export default function Login() {
  const { login } = useAuth();
  const nav = useNavigate();
  const [f, setF] = useState({ email: '', password: '' });
  const [err, setErr] = useState('');
  const [busy, setBusy] = useState(false);
  const submit = async (e) => {
    e.preventDefault(); setErr(''); setBusy(true);
    try { const u = await login(f.email.trim(), f.password); nav(homeFor(u.role)); }
    catch (ex) { setErr(errMsg(ex)); } finally { setBusy(false); }
  };
  return (
    <div className="auth"><form className="box" onSubmit={submit}>
      <h1>Smart Face Attendance</h1><p className="muted">Sign in to your account</p>
      <Alert>{err}</Alert>
      <Field label="Email" name="email" type="email" value={f.email} onChange={(k, v) => setF({ ...f, [k]: v })} required autoComplete="username" />
      <Field label="Password" name="password" type="password" value={f.password} onChange={(k, v) => setF({ ...f, [k]: v })} required autoComplete="current-password" />
      <button className="btn primary" style={{ width: '100%' }} disabled={busy}>{busy ? 'Signing in...' : 'Sign in'}</button>
      <div className="row between" style={{ marginTop: '1rem' }}><Link to="/forgot-password">Forgot password?</Link><span><Link to="/register">Student sign-up</Link> · <Link to="/register-faculty">Faculty sign-up</Link></span></div>
    </form></div>
  );
}
