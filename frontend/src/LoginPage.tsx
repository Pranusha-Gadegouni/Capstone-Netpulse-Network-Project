import { useState } from 'react'
import { Activity, Eye, EyeOff, ArrowRight } from 'lucide-react'
import { useAuth } from './auth-context'

export default function LoginPage() {
  const { login } = useAuth()
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [visible, setVisible] = useState(false)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setLoading(true)
    setError('')
    try {
      await login(username, password)
      setPassword('')
    } catch {
      setPassword('')
      setError('Unable to sign in. Check your credentials and try again.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <main className="login-page">
      <div className="login-shell">
        <div className="login-brand"><span><Activity aria-hidden="true" /></span> netpulse<span className="login-period">.</span></div>
        <div className="login-heading"><p>NETWORK OPERATIONS</p><h1>Sign in</h1><span>Access your network inventory.</span></div>
        <form className="login-form" onSubmit={submit}>
          <label htmlFor="username">Username</label>
          <input id="username" autoComplete="username" required maxLength={100} value={username} onChange={(event) => setUsername(event.target.value)} />
          <label htmlFor="password">Password</label>
          <div className="password-field">
            <input id="password" type={visible ? 'text' : 'password'} autoComplete="current-password" required maxLength={1024} value={password} onChange={(event) => setPassword(event.target.value)} />
            <button type="button" title={visible ? 'Hide password' : 'Show password'} aria-label={visible ? 'Hide password' : 'Show password'} onClick={() => setVisible(!visible)}>{visible ? <EyeOff /> : <Eye />}</button>
          </div>
          {error && <p className="login-error" role="alert">{error}</p>}
          <button className="login-submit" disabled={loading} type="submit">{loading ? 'Signing in...' : 'Sign in'} <ArrowRight aria-hidden="true" /></button>
        </form>
        <div className="login-footer">NETPULSE <span>/</span> DEVICE OPERATIONS</div>
      </div>
    </main>
  )
}