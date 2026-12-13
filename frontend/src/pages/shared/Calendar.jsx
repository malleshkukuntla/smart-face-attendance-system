import { get } from '../../api/client.js';
import CrudPage from '../../components/forms/CrudPage.jsx';
import { useAuth } from '../../context/AuthContext.jsx';

export default function Calendar() {
  const { user } = useAuth();
  return (
    <>
      <h1>Academic calendar</h1>
      <p className="muted">Holidays are excluded from attendance percentages. Exams, events and working-day overrides are informational.</p>
      <CrudPage title="Calendar events" endpoint="/holidays" readOnly={user.role !== 'admin'} defaults={{ kind: 'holiday' }}
        columns={[{ key: 'date', label: 'Date' }, { key: 'name', label: 'Name' }, { key: 'kind', label: 'Type' }]}
        fields={[{ name: 'date', label: 'Date', type: 'date' }, { name: 'name', label: 'Name' },
          { name: 'kind', label: 'Type', type: 'select', options: ['holiday', 'working', 'exam', 'event'].map((k) => ({ value: k, label: k })) }]} />
    </>
  );
}
