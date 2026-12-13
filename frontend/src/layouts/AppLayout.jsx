import { useState } from 'react';
import { NavLink, Outlet, useNavigate } from 'react-router-dom';
import NotificationBell from '../components/notifications/NotificationBell.jsx';
import { useAuth } from '../context/AuthContext.jsx';
import useOnline from '../hooks/useOnline.js';

const MENUS = {
  admin: [['/admin', 'Dashboard'], ['/admin/users', 'Users'], ['/admin/faculty-requests', 'Faculty requests'], ['/admin/academics', 'Academics'], ['/admin/timetable', 'Timetable'],
    ['/calendar', 'Academic calendar'], ['/records', 'Attendance records'], ['/leaves', 'Leave requests'], ['/reports', 'Reports'],
    ['/admin/audit', 'Audit logs'], ['/admin/system', 'System & backups']],
  faculty: [['/faculty', 'Dashboard'], ['/faculty/sessions', 'Attendance sessions'], ['/records', 'Attendance records'], ['/timetable', 'My timetable'],
    ['/leaves', 'Leave requests'], ['/reports', 'Reports'], ['/calendar', 'Academic calendar']],
  student: [['/student', 'Dashboard'], ['/student/face', 'Face enrollment'], ['/records', 'My attendance'], ['/timetable', 'Timetable'],
    ['/calendar', 'Academic calendar'], ['/leaves', 'Leave requests']],
};

export default function AppLayout() {
  const { user, logout } = useAuth();
  const nav = useNavigate();
  const online = useOnline();
  const [open, setOpen] = useState(false);
  const items = [...MENUS[user.role], ['/notifications', 'Notifications'], ['/profile', 'Profile']];
  return (
    <div className="shell">
      <aside className={`sidebar ${open ? 'open' : ''}`} onClick={() => setOpen(false)}>
        <div className="logo">Smart Attendance<small>{user.role.toUpperCase()} PORTAL</small></div>
        <nav>{items.map(([to, label]) => <NavLink key={to} to={to} end>{label}</NavLink>)}</nav>
      </aside>
      <div className="main">
        <header className="topbar">
          <div className="row">
            <button className="btn sm menu-btn" onClick={() => setOpen(!open)} aria-label="Menu">Menu</button>
            <strong>{user.full_name}</strong>
            <span className={`badge-online ${online ? '' : 'off'}`}>{online ? 'Online' : 'Offline'}</span>
          </div>
          <div className="row"><NotificationBell />
            <button className="btn sm" onClick={async () => { await logout(); nav('/login'); }}>Logout</button></div>
        </header>
        <main className="content"><Outlet /></main>
      </div>
    </div>
  );
}
