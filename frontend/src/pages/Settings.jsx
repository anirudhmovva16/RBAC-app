import { useEffect, useState } from 'react'
import { api, errMsg } from '../api/client'

export default function Settings() {
  const [settings, setSettings] = useState([])
  const [edits, setEdits] = useState({})
  const [msg, setMsg] = useState('')
  const [error, setError] = useState('')

  async function load() {
    try {
      const { data } = await api.get('/api/admin/settings')
      setSettings(data)
      setEdits(Object.fromEntries(data.map((s) => [s.key, s.value])))
    } catch (e) { setError(errMsg(e)) }
  }

  useEffect(() => { load() }, [])

  async function save(key) {
    setMsg(''); setError('')
    try {
      await api.put(`/api/admin/settings/${key}`, { value: String(edits[key]) })
      setMsg(`Saved "${key}".`)
      load()
    } catch (e) { setError(errMsg(e)) }
  }

  return (
    <>
      <h2>System Settings</h2>
      {msg && <p className="success-msg">{msg}</p>}
      {error && <p className="error">{error}</p>}
      <div className="card">
        <table>
          <thead><tr><th>Key</th><th>Value</th><th></th></tr></thead>
          <tbody>
            {settings.map((s) => (
              <tr key={s.key}>
                <td><strong>{s.key}</strong></td>
                <td>
                  <input
                    value={edits[s.key] ?? ''}
                    onChange={(e) => setEdits({ ...edits, [s.key]: e.target.value })}
                  />
                </td>
                <td><button className="primary" onClick={() => save(s.key)}>Save</button></td>
              </tr>
            ))}
            {settings.length === 0 && <tr><td colSpan="3" className="muted">No settings.</td></tr>}
          </tbody>
        </table>
      </div>
    </>
  )
}
