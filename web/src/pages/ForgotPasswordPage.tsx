import { useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { Alert } from '../components/Alert'
import { AuthLayout } from '../components/AuthLayout'
import { useAuth } from '../hooks/useAuth'
import { getAuthErrorMessage } from '../services/firebaseAuth'

export function ForgotPasswordPage() {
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
      eyebrow="Password recovery"
      title="Reset your password"
      description="Enter your account email and we will send a password reset link if the account exists."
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
              className="mb-1.5 block text-sm font-medium text-[#1A1A18]"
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
              className="h-11 w-full rounded-md border border-[#DDD7CE] bg-white px-3.5 text-sm text-[#1A1A18] placeholder:text-[#8E887E] focus:border-[#B44C2B] focus:outline-none"
              placeholder="you@example.com"
            />
          </div>

          <button
            type="submit"
            disabled={submitting || Boolean(configError)}
            className="h-11 w-full rounded-md bg-[#1A1A18] px-4 text-sm font-medium text-[#F6F3EE] transition-colors hover:bg-[#B44C2B] disabled:cursor-not-allowed disabled:opacity-50"
          >
            {submitting ? 'Sending link...' : 'Send reset link'}
          </button>
        </form>

        <p className="border-t border-[#DDD7CE] pt-5 text-sm text-[#5B5852]">
          Remembered your password?{' '}
          <Link to="/login" className="font-medium text-[#B44C2B] hover:underline">
            Back to sign in
          </Link>
        </p>
      </div>
    </AuthLayout>
  )
}
