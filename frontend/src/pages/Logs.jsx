import { useCallback, useEffect, useState } from 'react'
import { api, errMsg } from '../api/client'

const fmt = (d) => (d ? new Date(d).toLocaleString() : '—')

export default function Logs() {
  const [rows, setRows] = useState([])
  const [total, setTotal] = useState(0)
  const [page, setPage] = useState(1)
  const [action, setAction] = useState('')
  const [error, setError] = useState('')
  const pageSize = 20

  const load = useCallback(async () => {
    setError('')
    try {
      const params = { page, page_size: pageSize }
      if (action) params.action = action
      const { data } = await api.get('/api/admin/logs', { params })
      setRows(data.items)
      setTotal(data.total)
    } catch (e) { setError(errMsg(e)) }
  }, [page, action])

  useEffect(() => { load() }, [load])

  const totalPages = Math.max(1, Math.ceil(total / pageSize))

  return (
    <>
      <h2>System Logs</h2>
      <div className="card" style={{ marginBottom: 16 }}>
        <div style={{ maxWidth: 280 }}>
          <label>Filter by action</label>
          <select value={action} onChange={(e) => { setPage(1); setAction(e.target.value) }}>
            <option value="">All actions</option>
            {['LOGIN', 'LOGOUT', 'CREATE_USER', 'UPDATE_USER', 'DELETE_USER',
              'UPDATE_SELF', 'CHANGE_PASSWORD', 'UPDATE_SETTING'].map((a) =>
              <option key={a} value={a}>{a}</option>)}
          </select>
        </div>
      </div>

      {error && <p className="error">{error}</p>}

      <div className="card">
        <table>
          <thead>
            <tr><th>Time</th><th>Action</th><th>Actor</th><th>Target</th><th>Details</th></tr>
          </thead>
          <tbody>
            {rows.map((l) => (
              <tr key={l.id}>
                <td className="muted">{fmt(l.timestamp)}</td>
                <td><strong>{l.action}</strong></td>
                <td>{l.actor_email || '—'}</td>
                <td>{l.target_email || '—'}</td>
                <td className="muted">{l.details || '—'}</td>
              </tr>
            ))}
            {rows.length === 0 && <tr><td colSpan="5" className="muted">No log entries.</td></tr>}
          </tbody>
        </table>
        <div className="row between" style={{ marginTop: 14 }}>
          <span className="muted">{total} entries · page {page} of {totalPages}</span>
          <div className="row">
            <button disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>← Prev</button>
            <button disabled={page >= totalPages} onClick={() => setPage((p) => p + 1)}>Next →</button>
          </div>
        </div>
      </div>
    </>
  )
}
