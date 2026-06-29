import { useState } from 'react'
import { Navigate, useNavigate } from 'react-router-dom'
import { errMsg } from '../api/client'
import { useAuth } from '../context/AuthContext'

const DEMO = [
  ['Super Admin', 'superadmin@example.com', 'Super@123'],
  ['Admin', 'admin@example.com', 'Admin@123'],
  ['Manager', 'manager@example.com', 'Manager@123'],
  ['User', 'user@example.com', 'User@123'],
]

export default function Login() {
  const { user, login } = useAuth()
  const navigate = useNavigate()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  if (user) return <Navigate to="/dashboard" replace />

  async function submit(e) {
    e.preventDefault()
    setError('')
    setBusy(true)
    try {
      await login(email, password)
      navigate('/dashboard')
    } catch (err) {
      setError(errMsg(err, 'Login failed'))
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="login-wrap">
      <div className="card login-card">
        <h2 style={{ marginTop: 0 }}>🔐 Sign in</h2>
        <form onSubmit={submit}>
          <div className="field">
            <label>Email</label>
            <input
              type="email" value={email} required
              onChange={(e) => setEmail(e.target.value)}
              placeholder="you@example.com"
            />
          </div>
          <div className="field">
            <label>Password</label>
            <input
              type="password" value={password} required
              onChange={(e) => setPassword(e.target.value)}
              placeholder="••••••••"
            />
          </div>
          {error && <p className="error">{error}</p>}
          <button className="primary" type="submit" disabled={busy} style={{ width: '100%' }}>
            {busy ? 'Signing in…' : 'Sign in'}
          </button>
        </form>

        <div style={{ marginTop: 18 }}>
          <p className="muted" style={{ fontSize: 13 }}>Demo accounts (click to fill):</p>
          {DEMO.map(([label, em, pw]) => (
            <button
              key={em} className="ghost" style={{ display: 'block', width: '100%', textAlign: 'left', marginBottom: 6 }}
              onClick={() => { setEmail(em); setPassword(pw) }}
            >
              <strong>{label}</strong> — {em}
            </button>
          ))}
        </div>
      </div>
    </div>
  )
}
