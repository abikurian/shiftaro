import { useState } from 'react'
import { Link } from 'react-router-dom'
import { Alert } from '../components/Alert'
import { AuthLayout } from '../components/AuthLayout'
import { useAuth } from '../hooks/useAuth'

function formatTimestamp(iso: string | null): string {
  if (!iso) return 'Not verified'
  const date = new Date(iso)
  return Number.isNaN(date.getTime()) ? iso : date.toLocaleString()
}

export function AccountPage() {
  const { backendUser, accountError, refreshBackendUser, logout } = useAuth()
  const [signingOut, setSigningOut] = useState(false)
  const [refreshing, setRefreshing] = useState(false)

  async function handleLogout() {
    setSigningOut(true)
    try {
      await logout()
    } finally {
      setSigningOut(false)
    }
  }

  async function handleRefresh() {
    setRefreshing(true)
    try {
      await refreshBackendUser()
    } finally {
      setRefreshing(false)
    }
  }

  return (
    <AuthLayout
      title="Your Shiftaro profile"
      description="Your account details and verification status."
    >
      <div className="space-y-5">
        {accountError && <Alert variant="error">{accountError}</Alert>}

        {backendUser ? (
          <dl className="divide-y divide-[#C7CDC5] rounded-sm border border-[#C7CDC5] bg-white">
            <div className="flex flex-col gap-1 px-4 py-3 sm:flex-row sm:items-center sm:justify-between">
              <dt className="text-xs font-medium text-[#4F5A55] uppercase">Email</dt>
              <dd className="break-all text-sm text-[#14352B]">
                {backendUser.email}
              </dd>
            </div>
            <div className="flex flex-col gap-1 px-4 py-3 sm:flex-row sm:items-center sm:justify-between">
              <dt className="text-xs font-medium text-[#4F5A55] uppercase">Role</dt>
              <dd className="text-sm font-semibold capitalize text-[#14352B]">
                {backendUser.role}
              </dd>
            </div>
            <div className="flex flex-col gap-1 px-4 py-3 sm:flex-row sm:items-center sm:justify-between">
              <dt className="text-xs font-medium text-[#4F5A55] uppercase">Status</dt>
              <dd className="text-sm text-[#255F44]">
                {backendUser.is_active ? 'Active' : 'Inactive'}
              </dd>
            </div>
            <div className="flex flex-col gap-1 px-4 py-3 sm:flex-row sm:items-center sm:justify-between">
              <dt className="text-xs font-medium text-[#4F5A55] uppercase">
                Email verified
              </dt>
              <dd className="text-xs text-[#14352B]">
                {formatTimestamp(backendUser.email_verified_at)}
              </dd>
            </div>
          </dl>
        ) : (
          !accountError && (
            <Alert variant="info">No account details loaded yet.</Alert>
          )
        )}

        <div className="space-y-3">
          {backendUser?.role === 'worker' && (
            <Link
              to="/worker/jobs"
              className="flex min-h-12 w-full items-center justify-center rounded-sm bg-[#14352B] px-4 text-sm font-medium text-[#F7F4EE] transition-colors hover:bg-[#0E2720]"
            >
              Browse open shifts
            </Link>
          )}

          <button
            type="button"
            onClick={handleRefresh}
            disabled={refreshing}
            className="min-h-12 w-full rounded-sm border border-[#C7CDC5] bg-white px-4 text-sm font-medium text-[#14352B] transition-colors hover:border-[#14352B] disabled:cursor-not-allowed disabled:opacity-50"
          >
            {refreshing ? 'Refreshing...' : 'Refresh account details'}
          </button>

          <button
            type="button"
            onClick={handleLogout}
            disabled={signingOut}
            className={`min-h-12 w-full rounded-sm px-4 text-sm font-medium transition-colors disabled:cursor-not-allowed disabled:opacity-50 ${
              backendUser?.role === 'worker'
                ? 'border border-[#C7CDC5] bg-transparent text-[#14352B] hover:border-[#14352B]'
                : 'bg-[#14352B] text-[#F7F4EE] hover:bg-[#0E2720]'
            }`}
          >
            {signingOut ? 'Signing out...' : 'Sign out'}
          </button>
        </div>
      </div>
    </AuthLayout>
  )
}
