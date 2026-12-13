import { useState } from 'react';
import { get } from '../../api/client.js';
import CrudPage from '../../components/forms/CrudPage.jsx';
import useApi from '../../hooks/useApi.js';

const opt = (rows, label = 'name') => (rows || []).map((r) => ({ value: r.id, label: r[label] }));

export default function Academics() {
  const [tab, setTab] = useState('departments');
  const { data: depts } = useApi(() => get('/departments'), []);
  const { data: years } = useApi(() => get('/academic-years'), []);
  const { data: classes } = useApi(() => get('/classes'), []);
  const { data: subjects } = useApi(() => get('/subjects'), []);
  const { data: faculty } = useApi(() => get('/admin/faculty', { all: 1 }), []);
  const tabs = {
    departments: <CrudPage title="Departments" endpoint="/departments" columns={[{ key: 'name', label: 'Name' }, { key: 'code', label: 'Code' }]} fields={[{ name: 'name', label: 'Name' }, { name: 'code', label: 'Code' }]} />,
    years: <CrudPage title="Academic years" endpoint="/academic-years" columns={[{ key: 'name', label: 'Name' }, { key: 'start_date', label: 'Start' }, { key: 'end_date', label: 'End' }, { key: 'is_current', label: 'Current', render: (r) => (r.is_current ? 'Yes' : '') }]}
      fields={[{ name: 'name', label: 'Name (e.g. 2026-27)' }, { name: 'start_date', label: 'Start', type: 'date' }, { name: 'end_date', label: 'End', type: 'date' }, { name: 'is_current', label: 'Current year', type: 'checkbox' }]} />,
    semesters: <CrudPage title="Semesters" endpoint="/semesters" columns={[{ key: 'name', label: 'Name' }, { key: 'academic_year_id', label: 'Year', render: (r) => (years || []).find((y) => y.id === r.academic_year_id)?.name }, { key: 'start_date', label: 'Start' }, { key: 'end_date', label: 'End' }]}
      fields={[{ name: 'name', label: 'Name' }, { name: 'academic_year_id', label: 'Academic year', type: 'select', options: opt(years) }, { name: 'start_date', label: 'Start', type: 'date' }, { name: 'end_date', label: 'End', type: 'date' }]} />,
    classes: <CrudPage title="Classes" endpoint="/classes" columns={[{ key: 'name', label: 'Class' }, { key: 'department', label: 'Department' }, { key: 'academic_year', label: 'Year' }]}
      fields={[{ name: 'name', label: 'Name' }, { name: 'department_id', label: 'Department', type: 'select', options: opt(depts) }, { name: 'academic_year_id', label: 'Academic year', type: 'select', options: opt(years) }]} />,
    subjects: <CrudPage title="Subjects" endpoint="/subjects" columns={[{ key: 'code', label: 'Code' }, { key: 'name', label: 'Name' }, { key: 'department', label: 'Department' }]}
      fields={[{ name: 'code', label: 'Code' }, { name: 'name', label: 'Name' }, { name: 'department_id', label: 'Department', type: 'select', options: opt(depts) }]} />,
    assignments: <CrudPage title="Faculty assignments" endpoint="/faculty-assignments" columns={[{ key: 'faculty_name', label: 'Faculty' }, { key: 'class_name', label: 'Class' }, { key: 'subject_name', label: 'Subject' }]}
      fields={[{ name: 'faculty_id', label: 'Faculty', type: 'select', options: (faculty || []).map((f) => ({ value: f.id, label: f.full_name })) }, { name: 'class_id', label: 'Class', type: 'select', options: opt(classes) }, { name: 'subject_id', label: 'Subject', type: 'select', options: opt(subjects) }]} />,
  };
  return (
    <>
      <h1>Academic setup</h1>
      <div className="tabs">{Object.keys(tabs).map((t) => <button key={t} className={tab === t ? 'on' : ''} onClick={() => setTab(t)}>{t[0].toUpperCase() + t.slice(1)}</button>)}</div>
      {tabs[tab]}
    </>
  );
}
