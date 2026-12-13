export const fmtDate = (v) => (v ? new Date(v).toLocaleDateString() : '-');
export const fmtDateTime = (v) => (v ? new Date(v + (String(v).endsWith('Z') ? '' : 'Z')).toLocaleString() : '-');
export const pct = (v) => (v === null || v === undefined ? '-' : `${v}%`);
export const DAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday'];
