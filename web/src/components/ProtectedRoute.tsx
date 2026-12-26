import type { ReactNode } from 'react'
import { Navigate } from 'react-router-dom'
import { useAuth } from '../hooks/useAuth'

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
  const { firebaseUser, backendUser, loading, syncingBackend, needsOnboarding, accountError } =
    useAuth()

  if (loading || syncingBackend) {
    return <LoadingScreen />
  }
  if (!firebaseUser) {
    return <Navigate to="/login" replace />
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
  const { firebaseUser, backendUser, loading, syncingBackend } = useAuth()

  if (loading || syncingBackend) {
    return <LoadingScreen />
  }
  if (!firebaseUser) {
    return <Navigate to="/login" replace />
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
  const { firebaseUser, backendUser, loading, syncingBackend, needsOnboarding } = useAuth()

  if (loading || syncingBackend) {
    return <LoadingScreen />
  }
  if (!firebaseUser) {
    return <Navigate to="/login" replace />
  }
  if (firebaseUser.emailVerified) {
    if (needsOnboarding) {
      return <Navigate to="/onboard" replace />
    }
    if (backendUser) {
      return <Navigate to="/account" replace />
    }
  }
  return <>{children}</>
}
