import { useCallback, useRef, useState } from 'react'
import type { ReactNode } from 'react'
import { AuthContext } from './auth-context'
import type { User } from './auth-context'

function backendUrl(path: string) {
  const url = new URL(path, window.location.origin)
  if (url.origin !== window.location.origin || !/^\/(auth|devices|alerts|analytics)(\/|\?|$)/.test(path)) {
    throw new Error('Invalid API path.')
  }
  return url.pathname + url.search
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(null)
  const token = useRef<string | null>(null)
  const generation = useRef(0)
  const logout = useCallback(() => {
    generation.current += 1
    token.current = null
    setUser(null)
  }, [])
  const request = useCallback(async (path: string, init: RequestInit = {}) => {
    const activeToken = token.current
    const headers = new Headers(init.headers)
    if (activeToken) headers.set('Authorization', `Bearer ${activeToken}`)
    const response = await fetch(backendUrl(path), { ...init, headers })
    if (response.status === 401 && activeToken && token.current === activeToken) logout()
    return response
  }, [logout])
  async function login(username: string, password: string) {
    const attempt = ++generation.current
    const response = await fetch(backendUrl('/auth/login'), {
      method: 'POST', headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ username, password }),
    })
    if (!response.ok) throw new Error('Unable to sign in. Check your credentials and try again.')
    const result: { access_token: string } = await response.json()
    const profileResponse = await fetch(backendUrl('/auth/me'), {
      headers: { Authorization: `Bearer ${result.access_token}` },
    })
    if (!profileResponse.ok) throw new Error('Unable to sign in. Check your credentials and try again.')
    const profile: User = await profileResponse.json()
    if (generation.current !== attempt) return
    token.current = result.access_token
    setUser(profile)
  }
  return <AuthContext.Provider value={{ user, login, logout, request }}>{children}</AuthContext.Provider>
}
