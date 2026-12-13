import { Navigate, Outlet } from 'react-router-dom';
import { useAuth } from '../context/AuthContext.jsx';

export const homeFor = (role) => ({ admin: '/admin', faculty: '/faculty', student: '/student' }[role] || '/login');

export default function ProtectedRoute({ roles }) {
  const { user, ready } = useAuth();
  if (!ready) return <div className="center-screen">Loading...</div>;
  if (!user) return <Navigate to="/login" replace />;
  if (roles && !roles.includes(user.role)) return <Navigate to={homeFor(user.role)} replace />;
  return <Outlet />;
}
