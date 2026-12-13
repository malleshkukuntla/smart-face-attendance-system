export default function Field({ label, name, type = 'text', value, onChange, error, options, ...rest }) {
  const common = { id: name, name, value: value ?? '', ...rest, onChange: (e) => onChange(name, e.target.value) };
  if (type === 'checkbox') {
    return (
      <label className="f check"><input type="checkbox" checked={!!value} onChange={(e) => onChange(name, e.target.checked)} /> {label}</label>
    );
  }
  return (
    <label className="f">
      {label}
      {type === 'select' ? (
        <select {...common}><option value="">- select -</option>{(options || []).map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}</select>
      ) : type === 'textarea' ? <textarea rows={3} {...common} /> : <input type={type} {...common} />}
      {error && <div className="err">{error}</div>}
    </label>
  );
}
