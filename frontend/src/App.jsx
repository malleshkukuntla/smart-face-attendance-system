import { Navigate, Route, Routes } from 'react-router-dom';
import AppLayout from './layouts/AppLayout.jsx';
import ProtectedRoute, { homeFor } from './routes/ProtectedRoute.jsx';
import { useAuth } from './context/AuthContext.jsx';
import Login from './pages/auth/Login.jsx';
import Register from './pages/auth/Register.jsx';
import RegisterFaculty from './pages/auth/RegisterFaculty.jsx';
import FacultyRequests from './pages/admin/FacultyRequests.jsx';
import { ForgotPassword, ResetPassword } from './pages/auth/Recovery.jsx';
import Profile from './pages/shared/Profile.jsx';
import Notifications from './pages/shared/Notifications.jsx';
import Leaves from './pages/shared/Leaves.jsx';
import Timetable from './pages/shared/Timetable.jsx';
import Calendar from './pages/shared/Calendar.jsx';
import Records from './pages/shared/Records.jsx';
import Reports from './pages/shared/Reports.jsx';
import AdminDashboard from './pages/admin/AdminDashboard.jsx';
import Users from './pages/admin/Users.jsx';
import Academics from './pages/admin/Academics.jsx';
import TimetableAdmin from './pages/admin/TimetableAdmin.jsx';
import AuditLogs from './pages/admin/AuditLogs.jsx';
import SystemPage from './pages/admin/SystemPage.jsx';
import FacultyDashboard from './pages/faculty/FacultyDashboard.jsx';
import Sessions from './pages/faculty/Sessions.jsx';
import LiveSession from './pages/faculty/LiveSession.jsx';
import StudentDashboard from './pages/student/StudentDashboard.jsx';
import FaceEnroll from './pages/student/FaceEnroll.jsx';

function Home() {
  const { user, ready } = useAuth();
  if (!ready) return <div className="center-screen">Loading...</div>;
  return <Navigate to={user ? homeFor(user.role) : '/login'} replace />;
}

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Home />} />
      <Route path="/login" element={<Login />} />
      <Route path="/register" element={<Register />} />
      <Route path="/register-faculty" element={<RegisterFaculty />} />
      <Route path="/forgot-password" element={<ForgotPassword />} />
      <Route path="/reset-password" element={<ResetPassword />} />
      <Route element={<ProtectedRoute />}>
        <Route element={<AppLayout />}>
          <Route path="/profile" element={<Profile />} />
          <Route path="/notifications" element={<Notifications />} />
          <Route path="/calendar" element={<Calendar />} />
          <Route path="/records" element={<Records />} />
          <Route path="/leaves" element={<Leaves />} />
          <Route path="/timetable" element={<Timetable />} />
          <Route element={<ProtectedRoute roles={['admin', 'faculty']} />}>
            <Route path="/reports" element={<Reports />} />
          </Route>
          <Route element={<ProtectedRoute roles={['admin']} />}>
            <Route path="/admin" element={<AdminDashboard />} />
            <Route path="/admin/users" element={<Users />} />
            <Route path="/admin/faculty-requests" element={<FacultyRequests />} />
            <Route path="/admin/academics" element={<Academics />} />
            <Route path="/admin/timetable" element={<TimetableAdmin />} />
            <Route path="/admin/audit" element={<AuditLogs />} />
            <Route path="/admin/system" element={<SystemPage />} />
          </Route>
          <Route element={<ProtectedRoute roles={['faculty', 'admin']} />}>
            <Route path="/faculty/sessions" element={<Sessions />} />
            <Route path="/faculty/sessions/:id" element={<LiveSession />} />
          </Route>
          <Route element={<ProtectedRoute roles={['faculty']} />}>
            <Route path="/faculty" element={<FacultyDashboard />} />
          </Route>
          <Route element={<ProtectedRoute roles={['student']} />}>
            <Route path="/student" element={<StudentDashboard />} />
            <Route path="/student/face" element={<FaceEnroll />} />
          </Route>
        </Route>
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
