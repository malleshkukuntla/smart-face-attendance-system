export const Loading = ({ text = 'Loading...' }) => <div className="empty">{text}</div>;
export const Empty = ({ text = 'Nothing to show yet.' }) => <div className="empty">{text}</div>;
export const Alert = ({ type = 'error', children }) => (children ? <div className={`alert ${type}`}>{children}</div> : null);

export const Stat = ({ label, value, tone }) => (
  <div className={`stat ${tone || ''}`}><div className="v">{value ?? '-'}</div><div className="l">{label}</div></div>
);

export const Card = ({ title, actions, children }) => (
  <section className="card">
    {(title || actions) && <div className="row between" style={{ marginBottom: '.6rem' }}><h2 style={{ margin: 0 }}>{title}</h2><div className="row">{actions}</div></div>}
    {children}
  </section>
);

export function Modal({ title, onClose, children }) {
  return (
    <div className="modal-bg" onMouseDown={(e) => e.target === e.currentTarget && onClose()} role="dialog" aria-modal="true">
      <div className="modal"><div className="row between"><h2>{title}</h2><button className="btn sm" onClick={onClose} aria-label="Close">x</button></div>{children}</div>
    </div>
  );
}

export function Confirm({ title = 'Please confirm', message, confirmLabel = 'Confirm', danger, onConfirm, onCancel }) {
  return (
    <Modal title={title} onClose={onCancel}>
      <p>{message}</p>
      <div className="row" style={{ justifyContent: 'flex-end' }}>
        <button className="btn" onClick={onCancel}>Cancel</button>
        <button className={`btn ${danger ? 'danger' : 'primary'}`} onClick={onConfirm}>{confirmLabel}</button>
      </div>
    </Modal>
  );
}

export const Tag = ({ value }) => <span className={`tag ${value}`}>{value}</span>;

export const Progress = ({ value, min = 75 }) => (
  <div className={`bar ${value !== null && value < min ? 'low' : ''}`}><i style={{ width: `${Math.min(value || 0, 100)}%` }} /></div>
);
