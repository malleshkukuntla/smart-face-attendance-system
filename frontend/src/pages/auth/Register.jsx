
import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { errMsg, fieldErrors, get, post } from '../../api/client.js';
import { Alert } from '../../components/common/UI.jsx';
import Field from '../../components/forms/Field.jsx';
import useApi from '../../hooks/useApi.js';
import { isEmail, isPhone, passwordIssue } from '../../utils/validators.js';

export default function Register() {
  const nav = useNavigate();
  const { data: opts, error: optErr } = useApi(() => get('/public/options'), []);

  const [f, setF] = useState({
    full_name: '',
    roll_number: '',
    email: '',
    password: '',
    confirm_password: '',
    department_id: '',
    academic_year_id: '',
    class_id: '',
    phone: ''
  });

  const [errs, setErrs] = useState({});
  const [err, setErr] = useState('');
  const [busy, setBusy] = useState(false);

  // Clear class whenever department or academic year changes
  const set = (k, v) => {
    setF((x) => ({
      ...x,
      [k]: v,
      ...(k === 'department_id' || k === 'academic_year_id'
        ? { class_id: '' }
        : {})
    }));
  };

  const validate = () => {
    const e = {};

    if (f.full_name.trim().length < 3)
      e.full_name = 'Enter your full name';

    if (!f.roll_number.trim())
      e.roll_number = 'Required';

    if (!isEmail(f.email))
      e.email = 'Enter a valid email';

    if (!isPhone(f.phone))
      e.phone = 'Enter 10-15 digits';

    const p = passwordIssue(f.password);
    if (p) e.password = p;

    if (f.password !== f.confirm_password)
      e.confirm_password = 'Passwords do not match';

    if (!f.department_id)
      e.department_id = 'Select a department';

    if (!f.academic_year_id)
      e.academic_year_id = 'Select an academic year';

    return e;
  };

  const submit = async (ev) => {
    ev.preventDefault();
    setErr('');

    const e = validate();
    setErrs(e);

    if (Object.keys(e).length) return;

    setBusy(true);

    try {
      await post('/auth/register', f);
      nav('/login', { replace: true });
    } catch (ex) {
      setErrs(fieldErrors(ex));
      setErr(errMsg(ex));
    } finally {
      setBusy(false);
    }
  };

  // Show classes only after both selections are made
  const classes =
    f.department_id && f.academic_year_id
      ? (opts?.classes || []).filter(
          (c) =>
            String(c.department_id) === String(f.department_id) &&
            String(c.academic_year_id) === String(f.academic_year_id)
        )
      : [];

  return (
    <div className="auth">
      <form className="box wide" onSubmit={submit} noValidate>
        <h1>Student registration</h1>

        <p className="muted">
          Faculty can request an account on the faculty sign-up page;
          admin accounts are created only by the administrator.
        </p>

        <Alert>{optErr || err}</Alert>

        <div className="two">
          <Field
            label="Full name"
            name="full_name"
            value={f.full_name}
            onChange={set}
            error={errs.full_name}
          />

          <Field
            label="Roll number"
            name="roll_number"
            value={f.roll_number}
            onChange={set}
            error={errs.roll_number}
          />

          <Field
            label="Email"
            name="email"
            type="email"
            value={f.email}
            onChange={set}
            error={errs.email}
          />

          <Field
            label="Phone"
            name="phone"
            value={f.phone}
            onChange={set}
            error={errs.phone}
          />

          <Field
            label="Department"
            name="department_id"
            type="select"
            value={f.department_id}
            onChange={set}
            error={errs.department_id}
            options={(opts?.departments || []).map((d) => ({
              value: d.id,
              label: d.name
            }))}
          />

          <Field
            label="Academic year"
            name="academic_year_id"
            type="select"
            value={f.academic_year_id}
            onChange={set}
            error={errs.academic_year_id}
            options={(opts?.academic_years || []).map((y) => ({
              value: y.id,
              label: y.name
            }))}
          />

          <Field
            label="Class (optional)"
            name="class_id"
            type="select"
            value={f.class_id}
            onChange={set}
            error={errs.class_id}
            disabled={!f.department_id || !f.academic_year_id}
            options={classes.map((c) => ({
              value: c.id,
              label: c.name
            }))}
          />

          <span />

          <Field
            label="Password"
            name="password"
            type="password"
            value={f.password}
            onChange={set}
            error={errs.password}
            autoComplete="new-password"
          />

          <Field
            label="Confirm password"
            name="confirm_password"
            type="password"
            value={f.confirm_password}
            onChange={set}
            error={errs.confirm_password}
            autoComplete="new-password"
          />
        </div>

        <button
          className="btn primary"
          style={{ width: '100%' }}
          disabled={busy}
        >
          {busy ? 'Creating account...' : 'Register'}
        </button>

        <p style={{ textAlign: 'center' }}>
          Already registered? <Link to="/login">Sign in</Link>
          {' · '}
          <Link to="/register-faculty">
            Faculty? Request an account
          </Link>
        </p>
      </form>
    </div>
  );
}
