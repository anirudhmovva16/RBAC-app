import { useState } from 'react'
import { api, errMsg } from '../api/client'
import { useAuth } from '../context/AuthContext'

export default function Profile() {
  const { user, setUser } = useAuth()
  const [name, setName] = useState(user.name)
  const [email, setEmail] = useState(user.email)
  const [msg, setMsg] = useState('')
  const [err, setErr] = useState('')

  // password change
  const [cur, setCur] = useState('')
  const [next, setNext] = useState('')
  const [pwMsg, setPwMsg] = useState('')
  const [pwErr, setPwErr] = useState('')

  async function saveProfile(e) {
    e.preventDefault()
    setMsg(''); setErr('')
    try {
      const { data } = await api.patch('/api/users/me', { name, email })
      setUser(data)
      setMsg('Profile updated.')
    } catch (e) { setErr(errMsg(e)) }
  }

  async function changePassword(e) {
    e.preventDefault()
    setPwMsg(''); setPwErr('')
    try {
      await api.post('/api/users/me/password', {
        current_password: cur, new_password: next,
      })
      setCur(''); setNext('')
      setPwMsg('Password changed.')
    } catch (e) { setPwErr(errMsg(e)) }
  }

  return (
    <>
      <h2>My Profile</h2>
      <div className="grid" style={{ gridTemplateColumns: '1fr 1fr', alignItems: 'start' }}>
        <div className="card">
          <h3 style={{ marginTop: 0 }}>Details</h3>
          <form onSubmit={saveProfile}>
            <div className="field">
              <label>Name</label>
              <input value={name} onChange={(e) => setName(e.target.value)} required />
            </div>
            <div className="field">
              <label>Email</label>
              <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
            </div>
            <p className="muted">Role: <strong>{user.role}</strong> · Status: {user.status}</p>
            {msg && <p className="success-msg">{msg}</p>}
            {err && <p className="error">{err}</p>}
            <button className="primary" type="submit">Save changes</button>
          </form>
        </div>

        <div className="card">
          <h3 style={{ marginTop: 0 }}>Change Password</h3>
          <form onSubmit={changePassword}>
            <div className="field">
              <label>Current password</label>
              <input type="password" value={cur} onChange={(e) => setCur(e.target.value)} required />
            </div>
            <div className="field">
              <label>New password (min 8 chars)</label>
              <input type="password" value={next} minLength={8} onChange={(e) => setNext(e.target.value)} required />
            </div>
            {pwMsg && <p className="success-msg">{pwMsg}</p>}
            {pwErr && <p className="error">{pwErr}</p>}
            <button className="primary" type="submit">Update password</button>
          </form>
        </div>
      </div>
    </>
  )
}
