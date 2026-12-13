import { get } from '../../api/client.js';
import CrudPage from '../../components/forms/CrudPage.jsx';
import useApi from '../../hooks/useApi.js';
import { DAYS } from '../../utils/format.js';

export default function TimetableAdmin() {
  const { data: classes } = useApi(() => get('/classes'), []);
  const { data: subjects } = useApi(() => get('/subjects'), []);
  const { data: faculty } = useApi(() => get('/admin/faculty', { all: 1 }), []);
  return (
    <>
      <h1>Timetable management</h1>
      <p className="muted">The faculty member must already be assigned to the class and subject (Academics - Faculty assignments). Overlapping slots for a class or a teacher are rejected.</p>
      <CrudPage title="Timetable" endpoint="/timetables" defaults={{ weekday: 0 }}
        columns={[{ key: 'weekday', label: 'Day', render: (r) => DAYS[r.weekday] }, { key: 't', label: 'Time', render: (r) => `${r.start_time.slice(0, 5)}-${r.end_time.slice(0, 5)}` },
          { key: 'class_name', label: 'Class' }, { key: 'subject_name', label: 'Subject' }, { key: 'faculty_name', label: 'Faculty' }, { key: 'room', label: 'Room' }]}
        fields={[{ name: 'class_id', label: 'Class', type: 'select', options: (classes || []).map((c) => ({ value: c.id, label: c.name })) },
          { name: 'subject_id', label: 'Subject', type: 'select', options: (subjects || []).map((c) => ({ value: c.id, label: c.name })) },
          { name: 'faculty_id', label: 'Faculty', type: 'select', options: (faculty || []).map((c) => ({ value: c.id, label: c.full_name })) },
          { name: 'weekday', label: 'Weekday', type: 'select', options: DAYS.map((d, i) => ({ value: i, label: d })) },
          { name: 'start_time', label: 'Start', type: 'time' }, { name: 'end_time', label: 'End', type: 'time' }, { name: 'room', label: 'Room' }]} />
    </>
  );
}
