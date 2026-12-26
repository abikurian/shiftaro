import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Alert } from '../components/Alert'
import { AuthLayout } from '../components/AuthLayout'
import { useAuth } from '../hooks/useAuth'
import { getAuthErrorMessage } from '../services/firebaseAuth'

export function VerifyEmailPage() {
  const { firebaseUser, resendVerificationEmail, checkVerification, logout } = useAuth()
  const navigate = useNavigate()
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
      if (verified) {
        navigate('/account', { replace: true })
      } else {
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

  async function handleLogout() {
    await logout()
    navigate('/login', { replace: true })
  }

  return (
    <AuthLayout
      eyebrow="Email verification"
      title="Confirm your email"
      description="Open the verification link we sent to your inbox before completing your Shiftaro setup."
    >
      <div className="space-y-5">
        <div className="rounded-md border border-[#DDD7CE] bg-white px-4 py-3 text-sm">
          <p className="text-[#5B5852]">Signed in as</p>
          <p
            className="mt-0.5 break-all font-medium text-[#1A1A18]"
            style={{ fontFamily: 'var(--font-mono)' }}
          >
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
            className="h-11 w-full rounded-md bg-[#1A1A18] px-4 text-sm font-medium text-[#F6F3EE] transition-colors hover:bg-[#B44C2B] disabled:cursor-not-allowed disabled:opacity-50"
          >
            {checking ? 'Checking status...' : 'I have verified my email'}
          </button>

          <button
            type="button"
            onClick={handleResend}
            disabled={resending}
            className="h-11 w-full rounded-md border border-[#DDD7CE] bg-white px-4 text-sm font-medium text-[#1A1A18] transition-colors hover:border-[#1A1A18] disabled:cursor-not-allowed disabled:opacity-50"
          >
            {resending ? 'Sending email...' : 'Resend verification email'}
          </button>
        </div>

        <p className="border-t border-[#DDD7CE] pt-5 text-sm text-[#5B5852]">
          Wrong email?{' '}
          <button
            type="button"
            onClick={handleLogout}
            className="font-medium text-[#B44C2B] hover:underline"
          >
            Sign out
          </button>
        </p>
      </div>
    </AuthLayout>
  )
}
