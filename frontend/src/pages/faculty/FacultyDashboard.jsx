import { Link } from 'react-router-dom';
import { get } from '../../api/client.js';
import DataTable from '../../components/common/DataTable.jsx';
import { Alert, Card, Loading, Stat } from '../../components/common/UI.jsx';
import useApi from '../../hooks/useApi.js';
import { DAYS, pct } from '../../utils/format.js';

export default function FacultyDashboard() {
  const { data: d, loading, error } = useApi(() => get('/analytics/faculty'), []);
  if (loading) return <Loading />;
  if (error) return <Alert>{error}</Alert>;
  return (
    <>
      <h1>Faculty dashboard</h1>
      <div className="grid g4" style={{ marginBottom: '1rem' }}>
        <Stat label="Assigned class-subjects" value={d.assignments.length} /><Stat label="Sessions today" value={d.today.sessions} />
        <Stat label="Present today" value={d.today.present} tone="good" /><Stat label="Absent today" value={d.today.absent} tone={d.today.absent ? 'bad' : ''} />
      </div>
      <div className="grid g2">
        <Card title="Assigned classes & subjects" actions={<Link className="btn primary sm" to="/faculty/sessions">Start attendance</Link>}>
          <DataTable columns={[{ key: 'class_name', label: 'Class' }, { key: 'subject_name', label: 'Subject' }, { key: 'subject_code', label: 'Code' }]} rows={d.assignments} empty="No assignments yet. Ask the admin." />
        </Card>
        <Card title={`Today's timetable (${DAYS[(new Date().getDay() + 6) % 7]})`}>
          <DataTable columns={[{ key: 't', label: 'Time', render: (r) => `${r.start_time.slice(0, 5)}-${r.end_time.slice(0, 5)}` }, { key: 'class_name', label: 'Class' }, { key: 'subject_name', label: 'Subject' }, { key: 'room', label: 'Room' }]} rows={d.today_timetable} empty="No classes today." />
        </Card>
      </div>
      <Card title={`Low-attendance students (below ${d.threshold}%)`}>
        <DataTable columns={[{ key: 'roll_number', label: 'Roll' }, { key: 'student_name', label: 'Student' }, { key: 'percentage', label: 'Attendance', render: (r) => pct(r.percentage) }]}
          rows={d.low_attendance.map((r) => ({ ...r, id: r.student_id }))} empty="No students below the threshold." />
      </Card>
      <p className="muted">Total sessions held: {d.history_sessions}</p>
    </>
  );
}
