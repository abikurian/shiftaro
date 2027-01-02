import { useState, type FormEvent } from 'react'
import { Link, Navigate } from 'react-router-dom'
import { Alert } from '../components/Alert'
import { AuthLayout } from '../components/AuthLayout'
import { useRolePreference } from '../hooks/useRolePreference'
import { useAuth } from '../hooks/useAuth'
import { getAuthErrorMessage } from '../services/firebaseAuth'
import { getDefaultAuthenticatedRoute } from '../utils/routes'

export function LoginPage() {
  const { role, query } = useRolePreference()
  const { login, firebaseUser, backendUser, needsOnboarding, accountError, loading, configError } =
    useAuth()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)

  if (!loading && firebaseUser) {
    if (!firebaseUser.emailVerified) return <Navigate to={'/verify-email' + query} replace />
    if (needsOnboarding) return <Navigate to={'/onboard' + query} replace />
    if (backendUser || accountError) {
      return <Navigate to={getDefaultAuthenticatedRoute(backendUser?.role)} replace />
    }
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError(null)
    setSubmitting(true)
    try {
      await login(email, password)
    } catch (err) {
      setError(getAuthErrorMessage(err))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <AuthLayout
      title="Welcome back"
      description={
        role === 'worker' ? 'Sign in to find local shifts.'
        : role === 'employer' ? 'Sign in to hire your crew.'
        : 'Sign in to your Shiftaro account.'
      }
    >
      <div className="space-y-5">
        {configError && <Alert variant="error">{configError}</Alert>}
        {error && <Alert variant="error">{error}</Alert>}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label
              htmlFor="login-email"
              className="mb-1.5 block text-sm font-medium text-[#14352B]"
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
              className="min-h-12 w-full rounded-sm border border-[#C7CDC5] bg-white px-3.5 text-base text-[#14352B] placeholder:text-[#68746E] focus:border-[#14352B] focus:ring-1 focus:ring-[#14352B]"
              placeholder="you@example.com"
            />
          </div>

          <div>
            <div className="mb-1.5 flex items-center justify-between">
              <label
                htmlFor="login-password"
                className="block text-sm font-medium text-[#14352B]"
              >
                Password
              </label>
              <Link
                to={'/forgot-password' + query}
                className="text-sm -my-1.5 inline-flex min-h-11 items-center font-semibold text-[#14352B] underline underline-offset-4 hover:no-underline"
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
              className="min-h-12 w-full rounded-sm border border-[#C7CDC5] bg-white px-3.5 text-base text-[#14352B] placeholder:text-[#68746E] focus:border-[#14352B] focus:ring-1 focus:ring-[#14352B]"
              placeholder="Enter your password"
            />
          </div>

          <button
            type="submit"
            disabled={submitting || Boolean(configError)}
            className="min-h-12 w-full rounded-sm bg-[#14352B] px-4 text-sm font-medium text-[#F7F4EE] transition-colors hover:bg-[#0E2720] disabled:cursor-not-allowed disabled:opacity-50"
          >
            {submitting ? 'Signing in...' : 'Sign in'}
          </button>
        </form>

        <p className="text-sm text-[#4F5A55]">
          New to Shiftaro?{' '}
          <Link to={'/register' + query} className="-my-3 inline-flex min-h-11 items-center font-semibold text-[#14352B] underline underline-offset-4 hover:no-underline">
            Create an account
          </Link>
        </p>
      </div>
    </AuthLayout>
  )
}
