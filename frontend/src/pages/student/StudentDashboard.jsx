import { Link } from 'react-router-dom';
import { get } from '../../api/client.js';
import { BarCard, LineCard } from '../../components/charts/Charts.jsx';
import DataTable from '../../components/common/DataTable.jsx';
import { Alert, Card, Loading, Progress, Stat, Tag } from '../../components/common/UI.jsx';
import useApi from '../../hooks/useApi.js';
import { fmtDate, pct } from '../../utils/format.js';

export default function StudentDashboard() {
  const { data: d, loading, error } = useApi(() => get('/analytics/student'), []);
  const { data: face } = useApi(() => get('/face/status'), []);
  const { data: tt } = useApi(() => get('/timetables'), []);
  if (loading) return <Loading />;
  if (error) return <Alert>{error}</Alert>;
  const today = (new Date().getDay() + 6) % 7;
  return (
    <>
      <h1>Welcome, {d.student.name}</h1>
      <p className="muted">{d.student.roll_number} · {d.student.class_name || 'No class assigned yet - contact admin'} · {d.student.department}</p>
      {d.low_attendance && <Alert type="warn">Low attendance: {d.percentage}% is below the required {d.threshold}%.</Alert>}
      {face && !face.enrolled && <Alert type="info">Your face is not enrolled yet. <Link to="/student/face">Enroll now</Link> (or ask faculty to mark you manually).</Alert>}
      <div className="grid g4" style={{ marginBottom: '1rem' }}>
        <Stat label="Total classes" value={d.total_classes} /><Stat label="Attended" value={d.attended} tone="good" />
        <Stat label="Missed" value={d.missed} tone={d.missed ? 'bad' : ''} /><Stat label="Overall attendance" value={pct(d.percentage)} tone={d.low_attendance ? 'bad' : 'good'} />
      </div>
      <div className="grid g2">
        <Card title="Subject-wise attendance"><BarCard data={d.subjects.filter((s) => s.percentage !== null)} x="subject_name" y="percentage" /></Card>
        <Card title="Monthly attendance"><LineCard data={d.monthly} x="month" y="percentage" /></Card>
      </div>
      <Card title="Subjects">
        <DataTable columns={[{ key: 'subject_name', label: 'Subject' }, { key: 'present', label: 'Present' }, { key: 'total', label: 'Total' },
          { key: 'percentage', label: 'Percentage', render: (r) => <div style={{ minWidth: 120 }}>{pct(r.percentage)}<Progress value={r.percentage} min={d.threshold} /></div> }]}
          rows={d.subjects.map((s) => ({ ...s, id: s.subject_id }))} empty="No attendance sessions have been held for your class yet." />
      </Card>
      <div className="grid g2">
        <Card title="Recent attendance">
          <DataTable columns={[{ key: 'session_date', label: 'Date', render: (r) => fmtDate(r.session_date) }, { key: 'subject_name', label: 'Subject' },
            { key: 'status', label: 'Status', render: (r) => <Tag value={r.status} /> }]} rows={d.recent} empty="No records yet." />
        </Card>
        <Card title="Today's timetable">
          <DataTable columns={[{ key: 'start_time', label: 'Time', render: (r) => `${r.start_time.slice(0, 5)}-${r.end_time.slice(0, 5)}` }, { key: 'subject_name', label: 'Subject' }, { key: 'room', label: 'Room' }]}
            rows={(tt || []).filter((t) => t.weekday === today)} empty="No classes scheduled today." />
        </Card>
      </div>
    </>
  );
}
