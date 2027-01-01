import { useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { Alert } from '../components/Alert'
import { AuthLayout } from '../components/AuthLayout'
import { useRolePreference } from '../hooks/useRolePreference'
import { useAuth } from '../hooks/useAuth'
import { getAuthErrorMessage } from '../services/firebaseAuth'

export function ForgotPasswordPage() {
  const { query } = useRolePreference()
  const { sendReset, configError } = useAuth()
  const [email, setEmail] = useState('')
  const [submitting, setSubmitting] = useState(false)
  const [sent, setSent] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError(null)
    setSent(false)
    setSubmitting(true)
    try {
      await sendReset(email)
      setSent(true)
    } catch (err) {
      setError(getAuthErrorMessage(err))
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <AuthLayout
      title="Reset your password"
      description="Enter your email to request a reset link."
    >
      <div className="space-y-5">
        {configError && <Alert variant="error">{configError}</Alert>}
        {error && <Alert variant="error">{error}</Alert>}
        {sent && (
          <Alert variant="success">
            Reset link requested. Check your inbox and spam folder for instructions.
          </Alert>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label
              htmlFor="reset-email"
              className="mb-1.5 block text-sm font-medium text-[#14352B]"
            >
              Email address
            </label>
            <input
              id="reset-email"
              type="email"
              autoComplete="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="min-h-12 w-full rounded-sm border border-[#C7CDC5] bg-white px-3.5 text-base text-[#14352B] placeholder:text-[#68746E] focus:border-[#14352B] focus:ring-1 focus:ring-[#14352B]"
              placeholder="you@example.com"
            />
          </div>

          <button
            type="submit"
            disabled={submitting || Boolean(configError)}
            className="min-h-12 w-full rounded-sm bg-[#14352B] px-4 text-sm font-medium text-[#F7F4EE] transition-colors hover:bg-[#0E2720] disabled:cursor-not-allowed disabled:opacity-50"
          >
            {submitting ? 'Sending link...' : 'Send reset link'}
          </button>
        </form>

        <p className="text-sm text-[#4F5A55]">
          Remembered your password?{' '}
          <Link to={'/login' + query} className="-my-3 inline-flex min-h-11 items-center font-semibold text-[#14352B] underline underline-offset-4 hover:no-underline">
            Back to sign in
          </Link>
        </p>
      </div>
    </AuthLayout>
  )
}
