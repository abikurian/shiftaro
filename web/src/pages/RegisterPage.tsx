import { useState, type FormEvent } from 'react'
import { Link, Navigate, useNavigate } from 'react-router-dom'
import { Alert } from '../components/Alert'
import { AuthLayout } from '../components/AuthLayout'
import { useAuth } from '../hooks/useAuth'
import { getAuthErrorMessage } from '../services/firebaseAuth'

export function RegisterPage() {
  const { register, firebaseUser, backendUser, loading, configError } = useAuth()
  const navigate = useNavigate()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)

  if (!loading && firebaseUser) {
    if (!firebaseUser.emailVerified) return <Navigate to="/verify-email" replace />
    if (backendUser) return <Navigate to="/account" replace />
    return <Navigate to="/onboard" replace />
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
      navigate('/verify-email', { replace: true })
    } catch (err) {
      setError(getAuthErrorMessage(err))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <AuthLayout
      eyebrow="Registration"
      title="Create your account"
      description="Start with your email and password. After verifying your email, you will choose a worker or employer role."
    >
      <div className="space-y-5">
        {configError && <Alert variant="error">{configError}</Alert>}
        {error && <Alert variant="error">{error}</Alert>}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label
              htmlFor="register-email"
              className="mb-1.5 block text-sm font-medium text-[#1A1A18]"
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
              className="h-11 w-full rounded-md border border-[#DDD7CE] bg-white px-3.5 text-sm text-[#1A1A18] placeholder:text-[#8E887E] focus:border-[#B44C2B] focus:outline-none"
              placeholder="you@example.com"
            />
          </div>

          <div>
            <label
              htmlFor="register-password"
              className="mb-1.5 block text-sm font-medium text-[#1A1A18]"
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
              className="h-11 w-full rounded-md border border-[#DDD7CE] bg-white px-3.5 text-sm text-[#1A1A18] placeholder:text-[#8E887E] focus:border-[#B44C2B] focus:outline-none"
              placeholder="At least 12 characters"
            />
          </div>

          <div>
            <label
              htmlFor="register-confirm"
              className="mb-1.5 block text-sm font-medium text-[#1A1A18]"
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
              className="h-11 w-full rounded-md border border-[#DDD7CE] bg-white px-3.5 text-sm text-[#1A1A18] placeholder:text-[#8E887E] focus:border-[#B44C2B] focus:outline-none"
              placeholder="Re-enter your password"
            />
          </div>

          <button
            type="submit"
            disabled={submitting || Boolean(configError)}
            className="h-11 w-full rounded-md bg-[#1A1A18] px-4 text-sm font-medium text-[#F6F3EE] transition-colors hover:bg-[#B44C2B] disabled:cursor-not-allowed disabled:opacity-50"
          >
            {submitting ? 'Creating account...' : 'Create account'}
          </button>
        </form>

        <p className="border-t border-[#DDD7CE] pt-5 text-sm text-[#5B5852]">
          Already have an account?{' '}
          <Link to="/login" className="font-medium text-[#B44C2B] hover:underline">
            Sign in
          </Link>
        </p>
      </div>
    </AuthLayout>
  )
}
