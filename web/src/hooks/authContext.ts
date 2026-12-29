import { createContext, useContext } from 'react'
import type { User as FirebaseUser } from 'firebase/auth'
import type { BackendUser, PublicUserRole } from '../types/auth'

export interface AuthContextValue {
  firebaseUser: FirebaseUser | null
  backendUser: BackendUser | null
  loading: boolean
  syncingBackend: boolean
  needsOnboarding: boolean
  accountError: string | null
  configError: string | null
  register: (email: string, password: string) => Promise<void>
  login: (email: string, password: string) => Promise<void>
  logout: () => Promise<void>
  sendReset: (email: string) => Promise<void>
  resendVerificationEmail: () => Promise<void>
  checkVerification: () => Promise<boolean>
  completeOnboarding: (role: PublicUserRole) => Promise<BackendUser>
  refreshBackendUser: () => Promise<void>
}

export const AuthContext = createContext<AuthContextValue | null>(null)

export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext)
  if (!context) {
    throw new Error('useAuth must be used inside an AuthProvider')
  }
  return context
}
