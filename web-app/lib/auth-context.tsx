"use client"

import type React from "react"
import { createContext, useContext, useEffect, useState } from "react"

interface User { uid: string; email: string }

interface AuthContextType {
  user: User | null
  loading: boolean
  error: string | null
  signUp: (email: string, password: string) => Promise<User | null>
  signIn: (email: string, password: string) => Promise<User | null>
  signOut: () => Promise<void>
}

export const AuthContext = createContext<AuthContextType | undefined>(undefined)

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)

  // Hydrate user from a lightweight endpoint or by decoding cookie on the server
  useEffect(() => {
    const load = async () => {
      try {
        const res = await fetch('/api/auth/me', { cache: 'no-store' })
        if (res.ok) {
          const data = await res.json()
          setUser(data.user || null)
        }
      } catch {}
      setLoading(false)
    }
    load()
  }, [])

  useEffect(() => {
    if (process.env.NODE_ENV !== 'production') {
      fetch('/api/auth/debug').then(r => r.json()).then(info => {
        console.log('[AuthDebug]', info)
      }).catch(()=>{})
    }
  }, [])

  const signUp = async (email: string, password: string) => {
    setError(null)
    try {
      const res = await fetch('/api/auth/signup', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ email, password }) })
      const data = await res.json()
      if (!res.ok) throw new Error(data.error || 'Sign up failed')
      setUser({ uid: data.uid, email: data.email })
      return { uid: data.uid, email: data.email }
    } catch (e: any) {
      setError(e?.message || 'Sign up failed')
      return null
    }
  }

  const signIn = async (email: string, password: string) => {
    setError(null)
    try {
      const res = await fetch('/api/auth/signin', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ email, password }) })
      const data = await res.json()
      if (!res.ok) throw new Error(data.error || 'Sign in failed')
      setUser({ uid: data.uid, email: data.email })
      return { uid: data.uid, email: data.email }
    } catch (e: any) {
      setError(e?.message || 'Sign in failed')
      return null
    }
  }

  const signOut = async () => {
    setError(null)
    try {
      await fetch('/api/auth/signout', { method: 'POST' })
      setUser(null)
    } catch (e: any) {
      setError(e?.message || 'Sign out failed')
    }
  }

  return (
    <AuthContext.Provider value={{ user, loading, error, signUp, signIn, signOut }}>{children}</AuthContext.Provider>
  )
}

export function useAuth() {
  const context = useContext(AuthContext)
  if (context === undefined) {
    throw new Error("useAuth must be used within an AuthProvider")
  }
  return context
}
