import { useState, type ReactNode } from 'react'
import { Navigate } from 'react-router-dom'
import { useRolePreference } from '../hooks/useRolePreference'
import { useAuth } from '../hooks/useAuth'

// A direct visit needs sign-in. Losing an active session returns to the public page.
function useGuardedSession() {
  const auth = useAuth()
  const { firebaseUser } = auth
  const [hadSession, setHadSession] = useState(Boolean(firebaseUser))
  if (firebaseUser && !hadSession) setHadSession(true)
  return { ...auth, signedOutDestination: hadSession ? '/' : '/login' }
}

function LoadingScreen() {
  return (
    <div className="flex min-h-screen items-center justify-center bg-[#F6F3EE] px-6">
      <p className="text-sm text-[#5B5852]" role="status">
        Loading your Shiftaro session...
      </p>
    </div>
  )
}

export function RequireAccount({ children }: { children: ReactNode }) {
  const { firebaseUser, backendUser, loading, syncingBackend, needsOnboarding, accountError, signedOutDestination } =
    useGuardedSession()

  if (loading || syncingBackend) {
    return <LoadingScreen />
  }
  if (!firebaseUser) {
    return <Navigate to={signedOutDestination} replace />
  }
  if (!firebaseUser.emailVerified) {
    return <Navigate to="/verify-email" replace />
  }
  if (needsOnboarding) {
    return <Navigate to="/onboard" replace />
  }
  if (!backendUser && !accountError) {
    return <LoadingScreen />
  }
  return <>{children}</>
}

export function RequireVerified({ children }: { children: ReactNode }) {
  const { firebaseUser, backendUser, loading, syncingBackend, signedOutDestination } =
    useGuardedSession()

  if (loading || syncingBackend) {
    return <LoadingScreen />
  }
  if (!firebaseUser) {
    return <Navigate to={signedOutDestination} replace />
  }
  if (!firebaseUser.emailVerified) {
    return <Navigate to="/verify-email" replace />
  }
  if (backendUser) {
    return <Navigate to="/account" replace />
  }
  return <>{children}</>
}

export function RequireFirebaseUser({ children }: { children: ReactNode }) {
  const { query } = useRolePreference()
  const { firebaseUser, backendUser, loading, syncingBackend, needsOnboarding, accountError, signedOutDestination } =
    useGuardedSession()

  if (loading || syncingBackend) {
    return <LoadingScreen />
  }
  if (!firebaseUser) {
    return <Navigate to={signedOutDestination} replace />
  }
  if (firebaseUser.emailVerified) {
    if (needsOnboarding) {
      return <Navigate to={'/onboard' + query} replace />
    }
    if (backendUser || accountError) {
      return <Navigate to="/account" replace />
    }
  }
  return <>{children}</>
}
