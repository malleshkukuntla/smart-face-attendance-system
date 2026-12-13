import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { get } from '../../api/client.js';

export default function NotificationBell() {
  const [n, setN] = useState(0);
  useEffect(() => {
    let alive = true;
    const load = () => get('/notifications', { per_page: 1, unread: 1 }).then((d) => alive && setN(d.unread_count)).catch(() => {});
    load();
    const t = setInterval(load, 30000);
    return () => { alive = false; clearInterval(t); };
  }, []);
  return <Link to="/notifications" className="bell" aria-label="Notifications">Notifications{n > 0 && <span className="n">{n}</span>}</Link>;
}
