import { useState, type FormEvent } from 'react'
import { Link, Navigate, useNavigate } from 'react-router-dom'
import { Alert } from '../components/Alert'
import { AuthLayout } from '../components/AuthLayout'
import { useRolePreference } from '../hooks/useRolePreference'
import { useAuth } from '../hooks/useAuth'
import { getAuthErrorMessage } from '../services/firebaseAuth'

export function RegisterPage() {
  const { role, query } = useRolePreference()
  const { register, firebaseUser, backendUser, loading, configError } = useAuth()
  const navigate = useNavigate()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)

  if (!loading && firebaseUser) {
    if (!firebaseUser.emailVerified) return <Navigate to={'/verify-email' + query} replace />
    if (backendUser) return <Navigate to="/account" replace />
    return <Navigate to={'/onboard' + query} replace />
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError(null)

    if (password.length < 12) {
      setError('Password must be at least 12 characters long.')
      return
    }
    if (password.length > 128) {
      setError('Password must be at most 128 characters long.')
      return
    }
    if (password !== confirmPassword) {
      setError('Passwords do not match.')
      return
    }

    setSubmitting(true)
    try {
      await register(email, password)
      navigate('/verify-email' + query, { replace: true })
    } catch (err) {
      setError(getAuthErrorMessage(err))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <AuthLayout
      title="Create your account"
      description={
        role ? `Verify your email, then confirm your ${role} role.`
          : 'Verify your email, then choose your role.'
      }
    >
      <div className="space-y-5">
        {configError && <Alert variant="error">{configError}</Alert>}
        {error && <Alert variant="error">{error}</Alert>}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label
              htmlFor="register-email"
              className="mb-1.5 block text-sm font-medium text-[#14352B]"
            >
              Email address
            </label>
            <input
              id="register-email"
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
            <label
              htmlFor="register-password"
              className="mb-1.5 block text-sm font-medium text-[#14352B]"
            >
              Password
            </label>
            <input
              id="register-password"
              type="password"
              autoComplete="new-password"
              required
              minLength={12}
              maxLength={128}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="min-h-12 w-full rounded-sm border border-[#C7CDC5] bg-white px-3.5 text-base text-[#14352B] placeholder:text-[#68746E] focus:border-[#14352B] focus:ring-1 focus:ring-[#14352B]"
              placeholder="At least 12 characters"
            />
          </div>

          <div>
            <label
              htmlFor="register-confirm"
              className="mb-1.5 block text-sm font-medium text-[#14352B]"
            >
              Confirm password
            </label>
            <input
              id="register-confirm"
              type="password"
              autoComplete="new-password"
              required
              minLength={12}
              maxLength={128}
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
              className="min-h-12 w-full rounded-sm border border-[#C7CDC5] bg-white px-3.5 text-base text-[#14352B] placeholder:text-[#68746E] focus:border-[#14352B] focus:ring-1 focus:ring-[#14352B]"
              placeholder="Re-enter your password"
            />
          </div>

          <button
            type="submit"
            disabled={submitting || Boolean(configError)}
            className="min-h-12 w-full rounded-sm bg-[#14352B] px-4 text-sm font-medium text-[#F7F4EE] transition-colors hover:bg-[#0E2720] disabled:cursor-not-allowed disabled:opacity-50"
          >
            {submitting ? 'Creating account...' : 'Create account'}
          </button>
        </form>

        <p className="text-sm text-[#4F5A55]">
          Already have an account?{' '}
          <Link to={'/login' + query} className="-my-3 inline-flex min-h-11 items-center font-semibold text-[#14352B] underline underline-offset-4 hover:no-underline">
            Sign in
          </Link>
        </p>
      </div>
    </AuthLayout>
  )
}
