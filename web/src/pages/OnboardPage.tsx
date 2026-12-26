import { useState, type FormEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import { Alert } from '../components/Alert'
import { AuthLayout } from '../components/AuthLayout'
import { useAuth } from '../hooks/useAuth'
import { ApiError, type PublicUserRole } from '../types/auth'

const roleOptions: Array<{
  value: PublicUserRole
  label: string
  description: string
}> = [
  {
    value: 'worker',
    label: 'Worker',
    description: 'Find local event and hospitality shifts that match your availability.',
  },
  {
    value: 'employer',
    label: 'Employer',
    description: 'Post event shifts and recruit verified hospitality staff.',
  },
]

export function OnboardPage() {
  const { firebaseUser, completeOnboarding, logout } = useAuth()
  const navigate = useNavigate()
  const [role, setRole] = useState<PublicUserRole>('worker')
  const [submitting, setSubmitting] = useState(false)
  const [error, setError] = useState<string | null>(null)

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setError(null)
    setSubmitting(true)
    try {
      await completeOnboarding(role)
      navigate('/account', { replace: true })
    } catch (err) {
      if (err instanceof ApiError) {
        setError(err.message)
      } else if (err instanceof Error) {
        setError(err.message)
      } else {
        setError('Could not complete account setup. Please try again.')
      }
    } finally {
      setSubmitting(false)
    }
  }

  async function handleLogout() {
    await logout()
    navigate('/login', { replace: true })
  }

  return (
    <AuthLayout
      eyebrow="Account setup"
      title="Choose your role"
      description="Your email is verified. Pick how you will use Shiftaro to finish creating your account."
    >
      <div className="space-y-5">
        {firebaseUser?.email && (
          <p className="text-sm text-[#5B5852]">
            Verified email:{' '}
            <span
              className="font-medium text-[#1A1A18]"
              style={{ fontFamily: 'var(--font-mono)' }}
            >
              {firebaseUser.email}
            </span>
          </p>
        )}

        {error && <Alert variant="error">{error}</Alert>}

        <form onSubmit={handleSubmit} className="space-y-4">
          <fieldset className="space-y-3">
            <legend className="sr-only">Account role</legend>
            {roleOptions.map((option) => {
              const selected = role === option.value
              return (
                <label
                  key={option.value}
                  className={`flex cursor-pointer items-start gap-3 rounded-md border px-4 py-3.5 transition-colors ${
                    selected
                      ? 'border-[#1A1A18] bg-white'
                      : 'border-[#DDD7CE] bg-white/60 hover:border-[#5B5852]'
                  }`}
                >
                  <input
                    type="radio"
                    name="role"
                    value={option.value}
                    checked={selected}
                    onChange={() => setRole(option.value)}
                    className="mt-1 h-4 w-4 accent-[#B44C2B]"
                  />
                  <span>
                    <span className="block text-sm font-semibold text-[#1A1A18]">
                      {option.label}
                    </span>
                    <span className="mt-0.5 block text-xs leading-relaxed text-[#5B5852]">
                      {option.description}
                    </span>
                  </span>
                </label>
              )
            })}
          </fieldset>

          <button
            type="submit"
            disabled={submitting}
            className="h-11 w-full rounded-md bg-[#1A1A18] px-4 text-sm font-medium text-[#F6F3EE] transition-colors hover:bg-[#B44C2B] disabled:cursor-not-allowed disabled:opacity-50"
          >
            {submitting ? 'Saving account...' : 'Continue to account'}
          </button>
        </form>

        <p className="border-t border-[#DDD7CE] pt-5 text-sm text-[#5B5852]">
          Need to switch accounts?{' '}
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
