import { useState } from 'react';
import { download, errMsg, get } from '../../api/client.js';
import DataTable from '../../components/common/DataTable.jsx';
import Field from '../../components/forms/Field.jsx';
import { Alert, Card } from '../../components/common/UI.jsx';
import { useAuth } from '../../context/AuthContext.jsx';
import useApi from '../../hooks/useApi.js';

const TYPES = ['daily', 'weekly', 'monthly', 'semester', 'student', 'subject', 'class', 'department', 'faculty', 'low-attendance'];
const NEEDS = { daily: ['date'], weekly: ['start'], monthly: ['month'], semester: ['semester_id'], student: ['student_id'], subject: ['subject_id'], class: ['class_id'], department: ['department_id'], faculty: ['faculty_id'] };

export default function Reports() {
  const { user } = useAuth();
  const [type, setType] = useState('daily');
  const [p, setP] = useState({});
  const [res, setRes] = useState(null);
  const [err, setErr] = useState('');
  const { data: lookups } = useApi(async () => ({
    classes: await get('/classes'), subjects: await get('/subjects'), departments: await get('/departments'), semesters: await get('/semesters'),
    faculty: user.role === 'admin' ? await get('/admin/faculty', { all: 1 }) : [],
    students: user.role === 'admin' ? (await get('/admin/students', { per_page: 100 })).items : [],
  }), []);
  const needs = NEEDS[type] || [];
  const opts = (rows, label) => (rows || []).map((r) => ({ value: r.id, label: r[label] }));
  const params = Object.fromEntries(Object.entries(p).filter(([k, v]) => v && (needs.includes(k) || ['class_id', 'subject_id'].includes(k))));

  const run = async () => {
    setErr('');
    try { setRes(await get(`/reports/${type}`, params)); } catch (e) { setRes(null); setErr(errMsg(e)); }
  };
  const file = (fmt) => download(`/reports/${type}`, { ...params, format: fmt }, `${type}-report.${fmt}`).catch((e) => setErr(errMsg(e)));
  const set = (k, v) => setP({ ...p, [k]: v });
  const fieldFor = (k) => ({
    date: <Field key={k} label="Date" name="date" type="date" value={p.date} onChange={set} />,
    start: <Field key={k} label="Week starting" name="start" type="date" value={p.start} onChange={set} />,
    month: <Field key={k} label="Month" name="month" type="month" value={p.month} onChange={set} />,
    semester_id: <Field key={k} label="Semester" name="semester_id" type="select" value={p.semester_id} onChange={set} options={opts(lookups?.semesters, 'name')} />,
    student_id: <Field key={k} label="Student" name="student_id" type="select" value={p.student_id} onChange={set} options={(lookups?.students || []).map((s) => ({ value: s.id, label: `${s.roll_number} ${s.full_name}` }))} />,
    subject_id: <Field key={k} label="Subject" name="subject_id" type="select" value={p.subject_id} onChange={set} options={opts(lookups?.subjects, 'name')} />,
    class_id: <Field key={k} label="Class" name="class_id" type="select" value={p.class_id} onChange={set} options={opts(lookups?.classes, 'name')} />,
    department_id: <Field key={k} label="Department" name="department_id" type="select" value={p.department_id} onChange={set} options={opts(lookups?.departments, 'name')} />,
    faculty_id: <Field key={k} label="Faculty" name="faculty_id" type="select" value={p.faculty_id} onChange={set} options={opts(lookups?.faculty, 'full_name')} />,
  }[k]);
  return (
    <>
      <h1>Reports</h1>
      <Card title="Generate" actions={<div className="row no-print"><button className="btn" disabled={!res} onClick={() => file('csv')}>CSV</button><button className="btn" disabled={!res} onClick={() => file('pdf')}>PDF</button><button className="btn" disabled={!res} onClick={() => window.print()}>Print</button></div>}>
        <div className="no-print">
          <Field label="Report type" name="type" type="select" value={type} onChange={(_, v) => { setType(v); setP({}); setRes(null); }} options={TYPES.map((t) => ({ value: t, label: t.replace('-', ' ') }))} />
          <div className="two">{needs.map(fieldFor)}</div>
          {user.role === 'faculty' && <p className="muted">Faculty reports only include your own sessions.</p>}
          <button className="btn primary" onClick={run}>Generate</button>
        </div>
        <Alert>{err}</Alert>
      </Card>
      {res && <Card title={res.title}><DataTable columns={res.columns.map((c, i) => ({ key: String(i), label: c }))} rows={res.rows.map((r, i) => ({ id: i, ...Object.fromEntries(r.map((v, j) => [String(j), v])) }))} empty="No data for these filters." /></Card>}
    </>
  );
}
