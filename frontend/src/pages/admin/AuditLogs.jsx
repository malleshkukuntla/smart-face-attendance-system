import { useState } from 'react';
import { get } from '../../api/client.js';
import DataTable from '../../components/common/DataTable.jsx';
import { Alert, Card } from '../../components/common/UI.jsx';
import useApi from '../../hooks/useApi.js';
import { fmtDateTime } from '../../utils/format.js';

export default function AuditLogs() {
  const [page, setPage] = useState(1);
  const [action, setAction] = useState('');
  const { data, loading, error } = useApi(() => get('/audit-logs', { page, per_page: 25, action }), [page, action]);
  return (
    <>
      <h1>Audit logs</h1>
      <Card>
        <input className="inp" placeholder="Filter by action (e.g. login, face, attendance)" value={action} onChange={(e) => { setAction(e.target.value); setPage(1); }} style={{ maxWidth: 380, marginBottom: '.75rem' }} />
        <Alert>{error}</Alert>
        <DataTable loading={loading} rows={data?.items} empty="No log entries." pager={data && { page: data.page, pages: data.pages, total: data.total, onPage: setPage }}
          columns={[{ key: 'created_at', label: 'When', render: (r) => fmtDateTime(r.created_at) }, { key: 'actor', label: 'Actor' }, { key: 'action', label: 'Action' }, { key: 'entity', label: 'Entity' },
            { key: 'entity_id', label: 'ID' }, { key: 'ip_address', label: 'IP' }, { key: 'details', label: 'Details', render: (r) => (r.details ? JSON.stringify(r.details).slice(0, 80) : '') }]} />
      </Card>
    </>
  );
}
