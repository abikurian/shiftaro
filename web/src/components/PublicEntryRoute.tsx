import { Navigate } from 'react-router-dom'
import { useAuth } from '../hooks/useAuth'
import { LandingPage } from '../pages/LandingPage'

export function PublicEntryRoute() {
  const {
    firebaseUser,
    backendUser,
    loading,
    syncingBackend,
    needsOnboarding,
    accountError,
  } = useAuth()

  if (loading || syncingBackend) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-[#F7F4EE] px-6">
        <p className="text-sm font-medium text-[#4F5A55]" role="status">
          Loading Shiftaro...
        </p>
      </div>
    )
  }

  if (!firebaseUser) {
    return <LandingPage />
  }

  if (!firebaseUser.emailVerified) {
    return <Navigate to="/verify-email" replace />
  }

  if (needsOnboarding) {
    return <Navigate to="/onboard" replace />
  }

  if (backendUser || accountError) {
    return <Navigate to="/account" replace />
  }

  return <LandingPage />
}
