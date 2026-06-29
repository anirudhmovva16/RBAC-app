import { useCallback, useEffect, useState } from 'react'
import { api, errMsg } from '../api/client'
import { atLeast, useAuth } from '../context/AuthContext'

const fmt = (d) => (d ? new Date(d).toLocaleDateString() : '—')
const ROLES = ['USER', 'MANAGER', 'ADMIN', 'SUPER_ADMIN']
const STATUSES = ['ACTIVE', 'INACTIVE']

export default function Users() {
  const { user } = useAuth()
  const isAdmin = atLeast(user.role, 'ADMIN')

  const [rows, setRows] = useState([])
  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(1)
  const [pageSize] = useState(10)
  const [error, setError] = useState('')

  // filters
  const [search, setSearch] = useState('')
  const [role, setRole] = useState('')
  const [status, setStatus] = useState('')
  const [createdFrom, setCreatedFrom] = useState('')
  const [includeDeleted, setIncludeDeleted] = useState(false)

  // modal
  const [editing, setEditing] = useState(null) // user object or 'new'

  const load = useCallback(async () => {
    setError('')
    try {
      const params = { page, page_size: pageSize, include_deleted: includeDeleted }
      if (search) params.search = search
      if (role) params.role = role
      if (status) params.status = status
      if (createdFrom) params.created_from = new Date(createdFrom).toISOString()
      const { data } = await api.get('/api/users', { params })
      setRows(data.items)
      setTotal(data.total)
    } catch (e) { setError(errMsg(e)) }
  }, [page, pageSize, search, role, status, createdFrom, includeDeleted])

  useEffect(() => { load() }, [load])

  async function softDelete(u) {
    if (!confirm(`Soft-delete ${u.email}? The record stays in the DB (is_deleted=true).`)) return
    try { await api.delete(`/api/users/${u.id}`); load() }
    catch (e) { alert(errMsg(e)) }
  }

  async function exportCsv() {
    const params = {}
    if (search) params.search = search
    if (role) params.role = role
    if (status) params.status = status
    if (includeDeleted) params.include_deleted = true
    const res = await api.get('/api/users/export/csv', { params, responseType: 'blob' })
    const url = URL.createObjectURL(res.data)
    const a = document.createElement('a')
    a.href = url; a.download = 'users.csv'; a.click()
    URL.revokeObjectURL(url)
  }

  const totalPages = Math.max(1, Math.ceil(total / pageSize))

  return (
    <>
      <div className="row between">
        <h2>{isAdmin ? 'User Management' : 'My Team'}</h2>
        <div className="row">
          <button onClick={exportCsv}>⬇ Export CSV</button>
          {isAdmin && <button className="primary" onClick={() => setEditing('new')}>+ Create user</button>}
        </div>
      </div>

      <div className="card" style={{ marginBottom: 16 }}>
        <div className="row">
          <div style={{ flex: 2, minWidth: 200 }}>
            <label>Search (name / email)</label>
            <input value={search} onChange={(e) => { setPage(1); setSearch(e.target.value) }} placeholder="Search…" />
          </div>
          <div style={{ flex: 1, minWidth: 130 }}>
            <label>Role</label>
            <select value={role} onChange={(e) => { setPage(1); setRole(e.target.value) }}>
              <option value="">All</option>
              {ROLES.map((r) => <option key={r} value={r}>{r}</option>)}
            </select>
          </div>
          <div style={{ flex: 1, minWidth: 130 }}>
            <label>Status</label>
            <select value={status} onChange={(e) => { setPage(1); setStatus(e.target.value) }}>
              <option value="">All</option>
              {STATUSES.map((s) => <option key={s} value={s}>{s}</option>)}
            </select>
          </div>
          <div style={{ flex: 1, minWidth: 150 }}>
            <label>Created after</label>
            <input type="date" value={createdFrom} onChange={(e) => { setPage(1); setCreatedFrom(e.target.value) }} />
          </div>
        </div>
        {isAdmin && (
          <label style={{ marginTop: 10, display: 'flex', gap: 8, alignItems: 'center' }}>
            <input type="checkbox" style={{ width: 'auto' }} checked={includeDeleted}
              onChange={(e) => { setPage(1); setIncludeDeleted(e.target.checked) }} />
            Show soft-deleted accounts
          </label>
        )}
      </div>

      {error && <p className="error">{error}</p>}

      <div className="card">
        <table>
          <thead>
            <tr>
              <th>ID</th><th>Name</th><th>Email</th><th>Role</th><th>Status</th>
              <th>Created</th><th>Last login</th><th></th>
            </tr>
          </thead>
          <tbody>
            {rows.map((u) => (
              <tr key={u.id} style={{ opacity: u.is_deleted ? 0.5 : 1 }}>
                <td>{u.id}</td>
                <td>{u.name}</td>
                <td>{u.email}</td>
                <td>{u.role}</td>
                <td>
                  {u.is_deleted
                    ? <span className="badge deleted">DELETED</span>
                    : <span className={`badge ${u.status.toLowerCase()}`}>{u.status}</span>}
                </td>
                <td className="muted">{fmt(u.created_at)}</td>
                <td className="muted">{fmt(u.last_login)}</td>
                <td>
                  <div className="row">
                    <button className="ghost" onClick={() => setEditing(u)}>Edit</button>
                    {isAdmin && !u.is_deleted && u.id !== user.id && (
                      <button className="danger" onClick={() => softDelete(u)}>Delete</button>
                    )}
                  </div>
                </td>
              </tr>
            ))}
            {rows.length === 0 && <tr><td colSpan="8" className="muted">No users found.</td></tr>}
          </tbody>
        </table>

        <div className="row between" style={{ marginTop: 14 }}>
          <span className="muted">{total} result(s) · page {page} of {totalPages}</span>
          <div className="row">
            <button disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>← Prev</button>
            <button disabled={page >= totalPages} onClick={() => setPage((p) => p + 1)}>Next →</button>
          </div>
        </div>
      </div>

      {editing && (
        <UserModal
          mode={editing === 'new' ? 'create' : 'edit'}
          target={editing === 'new' ? null : editing}
          isAdmin={isAdmin}
          onClose={() => setEditing(null)}
          onSaved={() => { setEditing(null); load() }}
        />
      )}
    </>
  )
}

function UserModal({ mode, target, isAdmin, onClose, onSaved }) {
  const [name, setName] = useState(target?.name || '')
  const [email, setEmail] = useState(target?.email || '')
  const [password, setPassword] = useState('')
  const [role, setRole] = useState(target?.role || 'USER')
  const [status, setStatus] = useState(target?.status || 'ACTIVE')
  const [managerId, setManagerId] = useState(target?.manager_id || '')
  const [err, setErr] = useState('')
  const [busy, setBusy] = useState(false)

  async function save(e) {
    e.preventDefault()
    setErr(''); setBusy(true)
    try {
      if (mode === 'create') {
        const body = { name, email, password, role }
        if (managerId) body.manager_id = Number(managerId)
        await api.post('/api/users', body)
      } else {
        // Managers may edit name/email/status only; admins may also edit role.
        const body = { name, email, status }
        if (isAdmin) {
          body.role = role
          if (managerId !== '') body.manager_id = Number(managerId)
        }
        await api.patch(`/api/users/${target.id}`, body)
      }
      onSaved()
    } catch (e) { setErr(errMsg(e)) } finally { setBusy(false) }
  }

  return (
    <div className="modal-backdrop" onClick={onClose}>
      <div className="card modal" onClick={(e) => e.stopPropagation()}>
        <h3 style={{ marginTop: 0 }}>{mode === 'create' ? 'Create user' : `Edit ${target.email}`}</h3>
        <form onSubmit={save}>
          <div className="field">
            <label>Name</label>
            <input value={name} onChange={(e) => setName(e.target.value)} required />
          </div>
          <div className="field">
            <label>Email</label>
            <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
          </div>
          {mode === 'create' && (
            <div className="field">
              <label>Password (min 8 chars)</label>
              <input type="password" value={password} minLength={8} onChange={(e) => setPassword(e.target.value)} required />
            </div>
          )}
          {isAdmin && (
            <div className="field">
              <label>Role</label>
              <select value={role} onChange={(e) => setRole(e.target.value)}>
                <option value="USER">USER</option>
                <option value="MANAGER">MANAGER</option>
                {/* Only Super Admin can assign ADMIN/SUPER_ADMIN; backend enforces this too. */}
                <option value="ADMIN">ADMIN</option>
                <option value="SUPER_ADMIN">SUPER_ADMIN</option>
              </select>
            </div>
          )}
          {isAdmin && (
            <div className="field">
              <label>Manager ID (for USER accounts, optional)</label>
              <input value={managerId} onChange={(e) => setManagerId(e.target.value)} placeholder="e.g. 3" />
            </div>
          )}
          {mode === 'edit' && (
            <div className="field">
              <label>Status</label>
              <select value={status} onChange={(e) => setStatus(e.target.value)}>
                <option value="ACTIVE">ACTIVE</option>
                <option value="INACTIVE">INACTIVE</option>
              </select>
            </div>
          )}
          {err && <p className="error">{err}</p>}
          <div className="row between" style={{ marginTop: 8 }}>
            <button type="button" className="ghost" onClick={onClose}>Cancel</button>
            <button type="submit" className="primary" disabled={busy}>
              {busy ? 'Saving…' : 'Save'}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
