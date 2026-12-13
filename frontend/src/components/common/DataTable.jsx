import { Empty, Loading } from './UI.jsx';

export default function DataTable({ columns, rows, loading, empty, pager }) {
  if (loading) return <Loading />;
  if (!rows || rows.length === 0) return <Empty text={empty} />;
  return (
    <>
      <div className="table-wrap">
        <table>
          <thead><tr>{columns.map((c) => <th key={c.key}>{c.label}</th>)}</tr></thead>
          <tbody>
            {rows.map((r, i) => (
              <tr key={r.id ?? i}>{columns.map((c) => <td key={c.key}>{c.render ? c.render(r) : r[c.key] ?? '-'}</td>)}</tr>
            ))}
          </tbody>
        </table>
      </div>
      {pager && pager.pages > 1 && (
        <div className="pager">
          <span className="muted">{pager.total} records</span>
          <button className="btn sm" disabled={pager.page <= 1} onClick={() => pager.onPage(pager.page - 1)}>Prev</button>
          <span>Page {pager.page} / {pager.pages}</span>
          <button className="btn sm" disabled={pager.page >= pager.pages} onClick={() => pager.onPage(pager.page + 1)}>Next</button>
        </div>
      )}
    </>
  );
}
