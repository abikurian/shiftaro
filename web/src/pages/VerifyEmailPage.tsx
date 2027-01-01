import { useState } from 'react'
import { Alert } from '../components/Alert'
import { AuthLayout } from '../components/AuthLayout'
import { useAuth } from '../hooks/useAuth'
import { getAuthErrorMessage } from '../services/firebaseAuth'

export function VerifyEmailPage() {
  const { firebaseUser, resendVerificationEmail, checkVerification, logout } = useAuth()
  const [checking, setChecking] = useState(false)
  const [resending, setResending] = useState(false)
  const [message, setMessage] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  async function handleCheckStatus() {
    setError(null)
    setMessage(null)
    setChecking(true)
    try {
      const verified = await checkVerification()
      if (!verified) {
        setMessage('Your email is not verified yet. Open the link in your inbox, then check again.')
      }
    } catch (err) {
      setError(getAuthErrorMessage(err))
    } finally {
      setChecking(false)
    }
  }

  async function handleResend() {
    setError(null)
    setMessage(null)
    setResending(true)
    try {
      await resendVerificationEmail()
      setMessage('A new verification email has been sent.')
    } catch (err) {
      setError(getAuthErrorMessage(err))
    } finally {
      setResending(false)
    }
  }

  return (
    <AuthLayout
      title="Confirm your email"
      description="Open the link in your inbox, then return here to continue."
    >
      <div className="space-y-5">
        <div className="rounded-sm border border-[#C7CDC5] bg-white px-4 py-3 text-sm">
          <p className="text-[#4F5A55]">Signed in as</p>
          <p className="mt-0.5 break-all font-medium text-[#14352B]">
            {firebaseUser?.email ?? 'Unknown email'}
          </p>
        </div>

        {error && <Alert variant="error">{error}</Alert>}
        {message && <Alert variant="info">{message}</Alert>}

        <div className="space-y-3">
          <button
            type="button"
            onClick={handleCheckStatus}
            disabled={checking}
            className="min-h-12 w-full rounded-sm bg-[#14352B] px-4 text-sm font-medium text-[#F7F4EE] transition-colors hover:bg-[#0E2720] disabled:cursor-not-allowed disabled:opacity-50"
          >
            {checking ? 'Checking status...' : 'I have verified my email'}
          </button>

          <button
            type="button"
            onClick={handleResend}
            disabled={resending}
            className="min-h-12 w-full rounded-sm border border-[#C7CDC5] bg-white px-4 text-sm font-medium text-[#14352B] transition-colors hover:border-[#14352B] disabled:cursor-not-allowed disabled:opacity-50"
          >
            {resending ? 'Sending email...' : 'Resend verification email'}
          </button>
        </div>

        <p className="text-sm text-[#4F5A55]">
          Wrong email?{' '}
          <button
            type="button"
            onClick={logout}
            className="-my-3 inline-flex min-h-11 items-center font-semibold text-[#14352B] underline underline-offset-4 hover:no-underline"
          >
            Sign out
          </button>
        </p>
      </div>
    </AuthLayout>
  )
}
