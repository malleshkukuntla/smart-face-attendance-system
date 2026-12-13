import { get } from '../../api/client.js';
import { BarCard, LineCard } from '../../components/charts/Charts.jsx';
import DataTable from '../../components/common/DataTable.jsx';
import { Alert, Card, Loading, Stat } from '../../components/common/UI.jsx';
import useApi from '../../hooks/useApi.js';
import { fmtDateTime, pct } from '../../utils/format.js';

export default function AdminDashboard() {
  const { data: d, loading, error } = useApi(() => get('/analytics/admin'), []);
  if (loading) return <Loading />;
  if (error) return <Alert>{error}</Alert>;
  const t = d.totals;
  return (
    <>
      <h1>Admin dashboard</h1>
      <div className="grid g4" style={{ marginBottom: '1rem' }}>
        <Stat label="Students" value={t.students} /><Stat label="Faculty" value={t.faculty} /><Stat label="Departments" value={t.departments} /><Stat label="Classes" value={t.classes} />
        <Stat label="Attendance sessions" value={t.sessions} /><Stat label="Sessions today" value={d.today.sessions} /><Stat label="Present marks today" value={d.today.present_marks} />
        <Stat label="Overall attendance" value={pct(d.overall_percentage)} tone="good" />
      </div>
      <div className="grid g2">
        <Card title="Department-wise attendance"><BarCard data={d.department_wise.filter((x) => x.percentage !== null)} x="department" y="percentage" /></Card>
        <Card title="Monthly trend"><LineCard data={d.monthly} x="month" y="percentage" /></Card>
      </div>
      <div className="grid g2">
        <Card title={`Low attendance (below ${d.threshold}%) - ${d.low_attendance_count} students`}>
          <DataTable columns={[{ key: 'roll_number', label: 'Roll' }, { key: 'student_name', label: 'Student' }, { key: 'percentage', label: '%', render: (r) => pct(r.percentage) }]} rows={d.low_attendance.map((r) => ({ ...r, id: r.student_id }))} empty="None." />
        </Card>
        <Card title="Recent system activity">
          <DataTable columns={[{ key: 'created_at', label: 'When', render: (r) => fmtDateTime(r.created_at) }, { key: 'actor', label: 'Actor' }, { key: 'action', label: 'Action' }]} rows={d.recent_activity.map((r, i) => ({ ...r, id: i }))} empty="No activity." />
        </Card>
      </div>
    </>
  );
}
