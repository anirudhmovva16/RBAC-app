import { useState } from 'react'
import { NavLink, useNavigate } from 'react-router-dom'
import { atLeast, useAuth } from '../context/AuthContext'

export default function Layout({ children }) {
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const [theme, setTheme] = useState(
    document.documentElement.getAttribute('data-theme') || 'light'
  )

  function toggleTheme() {
    const next = theme === 'light' ? 'dark' : 'light'
    setTheme(next)
    document.documentElement.setAttribute('data-theme', next)
    localStorage.setItem('theme', next)
  }

  async function handleLogout() {
    await logout()
    navigate('/login')
  }

  return (
    <>
      <nav className="nav">
        <span className="brand">🔐 RBAC</span>
        <NavLink to="/dashboard">Dashboard</NavLink>
        <NavLink to="/profile">Profile</NavLink>
        {atLeast(user.role, 'MANAGER') && <NavLink to="/users">Users</NavLink>}
        {user.role === 'SUPER_ADMIN' && <NavLink to="/logs">Logs</NavLink>}
        {user.role === 'SUPER_ADMIN' && <NavLink to="/settings">Settings</NavLink>}
        <span className="spacer" />
        <span className="muted">
          {user.name} · <strong>{user.role}</strong>
        </span>
        <button className="ghost" onClick={toggleTheme} title="Toggle theme">
          {theme === 'light' ? '🌙' : '☀️'}
        </button>
        <button onClick={handleLogout}>Logout</button>
      </nav>
      <div className="container">{children}</div>
    </>
  )
}
