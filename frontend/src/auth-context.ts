import { createContext, useContext } from 'react'

export type User = { id: number; username: string; role: 'admin' | 'viewer'; is_active: boolean }
export type Auth = {
  user: User | null
  login: (username: string, password: string) => Promise<void>
  logout: () => void
  request: (path: string, init?: RequestInit) => Promise<Response>
}
export const AuthContext = createContext<Auth | null>(null)

export function useAuth() {
  const auth = useContext(AuthContext)
  if (!auth) throw new Error('AuthProvider is missing.')
  return auth
}