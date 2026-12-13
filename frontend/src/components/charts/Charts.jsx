import { Bar, BarChart, CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { Empty } from '../common/UI.jsx';

export function BarCard({ data, x, y, height = 240 }) {
  if (!data || !data.length) return <Empty text="No data yet." />;
  return (
    <ResponsiveContainer width="100%" height={height}>
      <BarChart data={data}><CartesianGrid strokeDasharray="3 3" stroke="#dbe3e9" /><XAxis dataKey={x} fontSize={12} /><YAxis domain={[0, 100]} fontSize={12} /><Tooltip /><Bar dataKey={y} fill="#0b6e6e" radius={[4, 4, 0, 0]} /></BarChart>
    </ResponsiveContainer>
  );
}

export function LineCard({ data, x, y, height = 240 }) {
  if (!data || !data.length) return <Empty text="No data yet." />;
  return (
    <ResponsiveContainer width="100%" height={height}>
      <LineChart data={data}><CartesianGrid strokeDasharray="3 3" stroke="#dbe3e9" /><XAxis dataKey={x} fontSize={12} /><YAxis domain={[0, 100]} fontSize={12} /><Tooltip /><Line type="monotone" dataKey={y} stroke="#0b6e6e" strokeWidth={2} dot /></LineChart>
    </ResponsiveContainer>
  );
}
