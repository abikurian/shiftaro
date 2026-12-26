import { useState, type FormEvent } from 'react'
import { Link, Navigate, useNavigate } from 'react-router-dom'
import { Alert } from '../components/Alert'
import { AuthLayout } from '../components/AuthLayout'
import { useAuth } from '../hooks/useAuth'
import { getAuthErrorMessage } from '../services/firebaseAuth'

export function LoginPage() {
  const { login, firebaseUser, backendUser, needsOnboarding, loading, configError } =
    useAuth()
  const navigate = useNavigate()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)

  if (!loading && firebaseUser) {
    if (!firebaseUser.emailVerified) return <Navigate to="/verify-email" replace />
    if (needsOnboarding) return <Navigate to="/onboard" replace />
    if (backendUser) return <Navigate to="/account" replace />
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError(null)
    setSubmitting(true)
    try {
      await login(email, password)
      navigate('/account', { replace: true })
    } catch (err) {
      setError(getAuthErrorMessage(err))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <AuthLayout
      eyebrow="Sign in"
      title="Welcome back"
      description="Sign in with your Shiftaro email and password to manage your account."
    >
      <div className="space-y-5">
        {configError && <Alert variant="error">{configError}</Alert>}
        {error && <Alert variant="error">{error}</Alert>}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label
              htmlFor="login-email"
              className="mb-1.5 block text-sm font-medium text-[#1A1A18]"
            >
              Email address
            </label>
            <input
              id="login-email"
              type="email"
              autoComplete="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="h-11 w-full rounded-md border border-[#DDD7CE] bg-white px-3.5 text-sm text-[#1A1A18] placeholder:text-[#8E887E] focus:border-[#B44C2B] focus:outline-none"
              placeholder="you@example.com"
            />
          </div>

          <div>
            <div className="mb-1.5 flex items-center justify-between">
              <label
                htmlFor="login-password"
                className="block text-sm font-medium text-[#1A1A18]"
              >
                Password
              </label>
              <Link
                to="/forgot-password"
                className="text-xs font-medium text-[#B44C2B] hover:underline"
              >
                Forgot password?
              </Link>
            </div>
            <input
              id="login-password"
              type="password"
              autoComplete="current-password"
              required
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="h-11 w-full rounded-md border border-[#DDD7CE] bg-white px-3.5 text-sm text-[#1A1A18] placeholder:text-[#8E887E] focus:border-[#B44C2B] focus:outline-none"
              placeholder="Enter your password"
            />
          </div>

          <button
            type="submit"
            disabled={submitting || Boolean(configError)}
            className="h-11 w-full rounded-md bg-[#1A1A18] px-4 text-sm font-medium text-[#F6F3EE] transition-colors hover:bg-[#B44C2B] disabled:cursor-not-allowed disabled:opacity-50"
          >
            {submitting ? 'Signing in...' : 'Sign in'}
          </button>
        </form>

        <p className="border-t border-[#DDD7CE] pt-5 text-sm text-[#5B5852]">
          New to Shiftaro?{' '}
          <Link to="/register" className="font-medium text-[#B44C2B] hover:underline">
            Create an account
          </Link>
        </p>
      </div>
    </AuthLayout>
  )
}
