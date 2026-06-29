import { createContext, useContext, useEffect, useState } from 'react'
import { api, tokens } from '../api/client'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(true)

  // On mount, if we have a token, resolve the current user.
  useEffect(() => {
    async function bootstrap() {
      if (!tokens.access) {
        setLoading(false)
        return
      }
      try {
        const { data } = await api.get('/api/users/me')
        setUser(data)
      } catch {
        tokens.clear()
      } finally {
        setLoading(false)
      }
    }
    bootstrap()
  }, [])

  async function login(email, password) {
    const { data } = await api.post('/api/auth/login', { email, password })
    tokens.set(data)
    const me = await api.get('/api/users/me')
    setUser(me.data)
    return me.data
  }

  async function logout() {
    try {
      await api.post('/api/auth/logout', { refresh_token: tokens.refresh })
    } catch {
      /* ignore */
    }
    tokens.clear()
    setUser(null)
  }

  return (
    <AuthContext.Provider value={{ user, setUser, login, logout, loading }}>
      {children}
    </AuthContext.Provider>
  )
}

export const useAuth = () => useContext(AuthContext)

// Role level helper mirrors the backend hierarchy.
export const ROLE_LEVEL = { USER: 1, MANAGER: 2, ADMIN: 3, SUPER_ADMIN: 4 }
export const atLeast = (role, min) =>
  (ROLE_LEVEL[role] || 0) >= (ROLE_LEVEL[min] || 0)
