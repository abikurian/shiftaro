import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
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
  const navigate = useNavigate()
  const [signingOut, setSigningOut] = useState(false)
  const [refreshing, setRefreshing] = useState(false)

  async function handleLogout() {
    setSigningOut(true)
    try {
      await logout()
      navigate('/login', { replace: true })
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
      eyebrow="Authenticated account"
      title="Your Shiftaro profile"
      description="Temporary account view backed by PostgreSQL while role dashboards are in development."
    >
      <div className="space-y-5">
        {accountError && <Alert variant="error">{accountError}</Alert>}

        {backendUser ? (
          <dl className="divide-y divide-[#DDD7CE] rounded-md border border-[#DDD7CE] bg-white">
            <div className="flex flex-col gap-1 px-4 py-3 sm:flex-row sm:items-center sm:justify-between">
              <dt className="text-xs font-medium text-[#5B5852] uppercase">Email</dt>
              <dd
                className="break-all text-sm text-[#1A1A18]"
                style={{ fontFamily: 'var(--font-mono)' }}
              >
                {backendUser.email}
              </dd>
            </div>
            <div className="flex flex-col gap-1 px-4 py-3 sm:flex-row sm:items-center sm:justify-between">
              <dt className="text-xs font-medium text-[#5B5852] uppercase">Role</dt>
              <dd className="text-sm font-semibold capitalize text-[#1A1A18]">
                {backendUser.role}
              </dd>
            </div>
            <div className="flex flex-col gap-1 px-4 py-3 sm:flex-row sm:items-center sm:justify-between">
              <dt className="text-xs font-medium text-[#5B5852] uppercase">Status</dt>
              <dd className="text-sm text-[#255F44]">
                {backendUser.is_active ? 'Active' : 'Inactive'}
              </dd>
            </div>
            <div className="flex flex-col gap-1 px-4 py-3 sm:flex-row sm:items-center sm:justify-between">
              <dt className="text-xs font-medium text-[#5B5852] uppercase">
                Email verified
              </dt>
              <dd
                className="text-xs text-[#1A1A18]"
                style={{ fontFamily: 'var(--font-mono)' }}
              >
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
          <button
            type="button"
            onClick={handleRefresh}
            disabled={refreshing}
            className="h-11 w-full rounded-md border border-[#DDD7CE] bg-white px-4 text-sm font-medium text-[#1A1A18] transition-colors hover:border-[#1A1A18] disabled:cursor-not-allowed disabled:opacity-50"
          >
            {refreshing ? 'Refreshing...' : 'Refresh account details'}
          </button>

          <button
            type="button"
            onClick={handleLogout}
            disabled={signingOut}
            className="h-11 w-full rounded-md bg-[#1A1A18] px-4 text-sm font-medium text-[#F6F3EE] transition-colors hover:bg-[#B44C2B] disabled:cursor-not-allowed disabled:opacity-50"
          >
            {signingOut ? 'Signing out...' : 'Sign out'}
          </button>
        </div>
      </div>
    </AuthLayout>
  )
}
