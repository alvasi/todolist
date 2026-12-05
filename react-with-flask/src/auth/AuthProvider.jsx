import React, { createContext, useContext, useEffect, useState } from 'react'
import { apiJson } from '../api/client'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(true)

  const refresh = async () => {
    try {
      const { response, data } = await apiJson('/api/me')
      if (response.ok && data?.user) {
        setUser(data.user)
        localStorage.setItem('user', JSON.stringify(data.user))
        return data.user
      }
      setUser(null)
      localStorage.removeItem('user')
      return null
    } catch {
      // Fail closed: do not trust a stale localStorage shell without /api/me
      setUser(null)
      localStorage.removeItem('user')
      return null
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    refresh()
  }, [])

  const login = async (username, password) => {
    const { response, data } = await apiJson('/api/login', {
      method: 'POST',
      body: JSON.stringify({ username, password }),
    })
    if (response.ok && data?.user) {
      setUser(data.user)
      localStorage.setItem('user', JSON.stringify(data.user))
    }
    return { response, data }
  }

  const logout = async () => {
    try {
      await apiJson('/api/logout', { method: 'POST' })
    } finally {
      setUser(null)
      localStorage.removeItem('user')
    }
  }

  return (
    <AuthContext.Provider value={{ user, loading, login, logout, refresh, setUser }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) {
    throw new Error('useAuth must be used within AuthProvider')
  }
  return ctx
}
