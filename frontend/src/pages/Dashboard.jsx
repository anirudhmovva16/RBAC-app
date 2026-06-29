import { useEffect, useState } from 'react'
import { api, errMsg } from '../api/client'

const fmt = (d) => (d ? new Date(d).toLocaleString() : '—')

function Stat({ value, label }) {
  return (
    <div className="card">
      <div className="stat-value">{value}</div>
      <div className="stat-label">{label}</div>
    </div>
  )
}

export default function Dashboard() {
  const [data, setData] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    api.get('/api/dashboard')
      .then((r) => setData(r.data))
      .catch((e) => setError(errMsg(e)))
  }, [])

  if (error) return <p className="error">{error}</p>
  if (!data) return <p>Loading…</p>

  return (
    <>
      <h2>Dashboard</h2>
      {data.role === 'USER' && <UserDash d={data} />}
      {data.role === 'MANAGER' && <ManagerDash d={data} />}
      {data.role === 'ADMIN' && <AdminDash d={data} />}
      {data.role === 'SUPER_ADMIN' && <SuperDash d={data} />}
    </>
  )
}

function UserDash({ d }) {
  return (
    <div className="grid">
      <div className="card">
        <h3 style={{ marginTop: 0 }}>My Profile</h3>
        <p><strong>{d.profile.name}</strong> ({d.profile.email})</p>
        <p>Role: <strong>{d.profile.role}</strong></p>
        <p>Account status: <span className={`badge ${d.account_status.toLowerCase()}`}>{d.account_status}</span></p>
        <p className="muted">Last login: {fmt(d.last_login)}</p>
      </div>
      <div className="card">
        <h3 style={{ marginTop: 0 }}>Recent Activity</h3>
        <ActivityList items={d.recent_activity} />
      </div>
    </div>
  )
}

function ManagerDash({ d }) {
  return (
    <>
      <div className="grid grid-stats">
        <Stat value={d.team_size} label="Team members" />
        <Stat value={d.active_members} label="Active" />
        <Stat value={d.inactive_members} label="Inactive" />
      </div>
      <div className="card" style={{ marginTop: 16 }}>
        <h3 style={{ marginTop: 0 }}>My Team</h3>
        <table>
          <thead><tr><th>Name</th><th>Email</th><th>Status</th><th>Last login</th></tr></thead>
          <tbody>
            {d.team.map((u) => (
              <tr key={u.id}>
                <td>{u.name}</td><td>{u.email}</td>
                <td><span className={`badge ${u.status.toLowerCase()}`}>{u.status}</span></td>
                <td className="muted">{fmt(u.last_login)}</td>
              </tr>
            ))}
            {d.team.length === 0 && <tr><td colSpan="4" className="muted">No team members yet.</td></tr>}
          </tbody>
        </table>
      </div>
      <div className="card" style={{ marginTop: 16 }}>
        <h3 style={{ marginTop: 0 }}>Recent Team Activity</h3>
        <ActivityList items={d.recent_team_activity} />
      </div>
    </>
  )
}

function AdminDash({ d }) {
  return (
    <div className="grid grid-stats">
      <Stat value={d.total_users} label="Total users" />
      <Stat value={d.total_managers} label="Total managers" />
      <Stat value={d.active_users} label="Active users" />
      <Stat value={d.inactive_users} label="Inactive users" />
      <Stat value={d.total_accounts} label="Total accounts" />
    </div>
  )
}

function SuperDash({ d }) {
  return (
    <>
      <div className="grid grid-stats">
        <Stat value={d.total_users} label="Users" />
        <Stat value={d.total_managers} label="Managers" />
        <Stat value={d.total_admins} label="Admins" />
        <Stat value={d.total_super_admins} label="Super Admins" />
        <Stat value={d.active_sessions} label="Active sessions" />
        <Stat value={d.active_users} label="Active users" />
        <Stat value={d.inactive_users} label="Inactive users" />
      </div>
      <div className="card" style={{ marginTop: 16 }}>
        <h3 style={{ marginTop: 0 }}>System Logs (recent)</h3>
        <table>
          <thead><tr><th>Time</th><th>Action</th><th>Actor</th><th>Details</th></tr></thead>
          <tbody>
            {d.recent_logs.map((l, i) => (
              <tr key={i}>
                <td className="muted">{fmt(l.timestamp)}</td>
                <td><strong>{l.action}</strong></td>
                <td>{l.actor_email || '—'}</td>
                <td className="muted">{l.details || '—'}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  )
}

function ActivityList({ items }) {
  if (!items || items.length === 0) return <p className="muted">No recent activity.</p>
  return (
    <ul style={{ paddingLeft: 18, margin: 0 }}>
      {items.map((a, i) => (
        <li key={i} style={{ marginBottom: 6 }}>
          <strong>{a.action}</strong> {a.details ? `— ${a.details}` : ''}
          <span className="muted"> · {fmt(a.timestamp)}</span>
        </li>
      ))}
    </ul>
  )
}
