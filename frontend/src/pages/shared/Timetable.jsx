import { get } from '../../api/client.js';
import { Alert, Card, Empty, Loading } from '../../components/common/UI.jsx';
import useApi from '../../hooks/useApi.js';
import { DAYS } from '../../utils/format.js';

export default function Timetable() {
  const { data, loading, error } = useApi(() => get('/timetables'), []);
  const today = (new Date().getDay() + 6) % 7;
  if (loading) return <Loading />;
  return (
    <>
      <h1>Timetable</h1><Alert>{error}</Alert>
      {!data?.length && <Empty text="No timetable has been published for you yet." />}
      <div className="grid g2">
        {DAYS.map((d, i) => { const rows = (data || []).filter((t) => t.weekday === i); return rows.length ? (
          <Card key={d} title={`${d}${i === today ? ' (today)' : ''}`}>
            {rows.map((t) => <div key={t.id} className="row between" style={{ padding: '.3rem 0', borderBottom: '1px solid var(--line)' }}><span>{t.start_time.slice(0, 5)}-{t.end_time.slice(0, 5)}</span><span>{t.subject_name} <span className="muted">{t.class_name} · {t.faculty_name}{t.room ? ` · ${t.room}` : ''}</span></span></div>)}
          </Card>) : null; })}
      </div>
    </>
  );
}
