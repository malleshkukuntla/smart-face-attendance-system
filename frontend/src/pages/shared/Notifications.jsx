
import { useState } from 'react';
import { get, post, put } from '../../api/client.js';
import { Alert, Card, Empty, Loading } from '../../components/common/UI.jsx';
import useApi from '../../hooks/useApi.js';
import { fmtDateTime } from '../../utils/format.js';
import { Link } from 'react-router-dom';
import { useAuth } from '../../context/AuthContext.jsx';

export default function Notifications() {
  const [page, setPage] = useState(1);
  const { user } = useAuth();
  const dashboard = user?.role === 'student'
    ? '/student'
    : user?.role === 'faculty'
      ? '/faculty'
      : '/admin';

  const { data, loading, error, reload } = useApi(
    () => get('/notifications', { page, per_page: 15 }),
    [page]
  );

  const read = async (n) => {
    if (!n.is_read) {
      await put(`/notifications/${n.id}/read`);
      reload();
    }
  };

  return (
    <>
      <h1>Notifications</h1>

      <Link to={dashboard} className="btn sm">
        Back to Dashboard
      </Link>

      <Card actions={
        <button className="btn sm" onClick={async () => {
          await post('/notifications/read-all');
          reload();
        }}>
          Mark all read
        </button>
      }>
        <Alert>{error}</Alert>

        {loading ? <Loading /> : !data.items.length
          ? <Empty text="You have no notifications." />
          : data.items.map((n) => (
            <div key={n.id} onClick={() => read(n)}
              style={{
                padding: '.6rem 0',
                borderBottom: '1px solid var(--line)',
                cursor: 'pointer',
                opacity: n.is_read ? 0.6 : 1
              }}>
              <div className="row between">
                <b>{n.title}</b>
                <span className="muted">{fmtDateTime(n.created_at)}</span>
              </div>
              <div>{n.message}</div>
            </div>
          ))}

        {data && data.pages > 1 && (
          <div className="pager">
            <button className="btn sm" disabled={page <= 1}
              onClick={() => setPage(page - 1)}>Prev</button>
            <span>Page {data.page}/{data.pages}</span>
            <button className="btn sm" disabled={page >= data.pages}
              onClick={() => setPage(page + 1)}>Next</button>
          </div>
        )}
      </Card>
    </>
  );
}
