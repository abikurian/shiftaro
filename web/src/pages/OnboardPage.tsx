import { useState, type FormEvent } from 'react'
import { useNavigate } from 'react-router-dom'
import { Alert } from '../components/Alert'
import { AuthLayout } from '../components/AuthLayout'
import { useRolePreference } from '../hooks/useRolePreference'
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
    description: 'Find local event and hospitality shifts.',
  },
  {
    value: 'employer',
    label: 'Employer',
    description: 'Post shifts and hire a crew.',
  },
]

export function OnboardPage() {
  const { role: preference } = useRolePreference()
  const { firebaseUser, completeOnboarding, logout } = useAuth()
  const navigate = useNavigate()
  const [role, setRole] = useState<PublicUserRole>(preference ?? 'worker')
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

  return (
    <AuthLayout
      title="Choose your role"
      description="How will you use Shiftaro?"
    >
      <div className="space-y-5">
        {firebaseUser?.email && (
          <p className="text-sm text-[#4F5A55]">
            Verified email:{' '}
            <span className="break-all font-medium text-[#14352B]">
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
                  className={`flex cursor-pointer items-start gap-3 rounded-sm border px-4 py-3.5 transition-colors ${
                    selected
                      ? 'border-[#14352B] bg-white'
                      : 'border-[#C7CDC5] bg-white/60 hover:border-[#4F5A55]'
                  }`}
                >
                  <input
                    type="radio"
                    name="role"
                    value={option.value}
                    checked={selected}
                    onChange={() => setRole(option.value)}
                    className="mt-1 h-4 w-4 shrink-0 accent-[#14352B]"
                  />
                  <span>
                    <span className="block text-sm font-semibold text-[#14352B]">
                      {option.label}
                    </span>
                    <span className="mt-0.5 block text-sm leading-relaxed text-[#4F5A55]">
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
            className="min-h-12 w-full rounded-sm bg-[#14352B] px-4 text-sm font-medium text-[#F7F4EE] transition-colors hover:bg-[#0E2720] disabled:cursor-not-allowed disabled:opacity-50"
          >
            {submitting ? 'Saving account...' : 'Continue to account'}
          </button>
        </form>

        <p className="text-sm text-[#4F5A55]">
          Need to switch accounts?{' '}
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
