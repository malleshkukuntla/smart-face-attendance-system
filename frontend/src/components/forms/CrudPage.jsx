import { useState } from 'react';
import { del, errMsg, fieldErrors, post, put } from '../../api/client.js';
import DataTable from '../common/DataTable.jsx';
import { Alert, Card, Confirm, Modal } from '../common/UI.jsx';
import { useToast } from '../../context/ToastContext.jsx';
import useApi from '../../hooks/useApi.js';
import { get } from '../../api/client.js';
import Field from './Field.jsx';

/** Config-driven list + create/edit/delete page. fields: [{name,label,type,options}] */
export default function CrudPage({ title, endpoint, columns, fields, readOnly = false, defaults = {}, reloadKey }) {
  const toast = useToast();
  const { data, loading, error, reload } = useApi(() => get(endpoint), [endpoint, reloadKey]);
  const [editing, setEditing] = useState(null);       // null | {} (new) | row
  const [form, setForm] = useState({});
  const [errs, setErrs] = useState({});
  const [formErr, setFormErr] = useState('');
  const [confirm, setConfirm] = useState(null);

  const open = (row) => { setEditing(row); setForm(row.id ? { ...row } : { ...defaults }); setErrs({}); setFormErr(''); };
  const change = (k, v) => setForm((f) => ({ ...f, [k]: v }));

  const save = async (e) => {
    e.preventDefault();
    const payload = {};
    fields.forEach((f) => { if (form[f.name] !== undefined) payload[f.name] = form[f.name]; });
    try {
      if (editing.id) await put(`${endpoint}/${editing.id}`, payload); else await post(endpoint, payload);
      toast.success('Saved'); setEditing(null); reload();
    } catch (ex) { setErrs(fieldErrors(ex)); setFormErr(errMsg(ex)); }
  };
  const remove = async () => {
    try { await del(`${endpoint}/${confirm.id}`); toast.success('Deleted'); reload(); } catch (ex) { toast.error(errMsg(ex)); }
    setConfirm(null);
  };

  const cols = readOnly ? columns : [...columns, {
    key: '_a', label: '', render: (r) => (
      <div className="row"><button className="btn sm" onClick={() => open(r)}>Edit</button>
        <button className="btn sm danger" onClick={() => setConfirm(r)}>Delete</button></div>),
  }];

  return (
    <Card title={title} actions={!readOnly && <button className="btn primary" onClick={() => open({})}>+ Add</button>}>
      <Alert>{error}</Alert>
      <DataTable columns={cols} rows={data || []} loading={loading} empty={`No ${title.toLowerCase()} yet.`} />
      {editing && (
        <Modal title={editing.id ? `Edit ${title}` : `Add ${title}`} onClose={() => setEditing(null)}>
          <form onSubmit={save}>
            <Alert>{formErr && !Object.keys(errs).length ? formErr : ''}</Alert>
            {fields.map((f) => <Field key={f.name} {...f} value={form[f.name]} onChange={change} error={errs[f.name]} />)}
            <div className="row" style={{ justifyContent: 'flex-end' }}>
              <button type="button" className="btn" onClick={() => setEditing(null)}>Cancel</button>
              <button className="btn primary">Save</button>
            </div>
          </form>
        </Modal>
      )}
      {confirm && <Confirm danger message="Delete this record? This cannot be undone." confirmLabel="Delete" onConfirm={remove} onCancel={() => setConfirm(null)} />}
    </Card>
  );
}
