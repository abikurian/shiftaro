import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from 'react'
import { onAuthStateChanged, type User as FirebaseUser } from 'firebase/auth'
import { firebaseConfigError, getFirebaseAuth } from '../config/firebase'
import { fetchCurrentBackendUser, onboardBackendUser } from '../services/api'
import {
  getFreshIdToken,
  loginWithFirebase,
  logoutFromFirebase,
  refreshVerificationStatus,
  registerWithFirebase,
  requestPasswordReset,
  resendVerification,
} from '../services/firebaseAuth'
import { ApiError, type BackendUser, type PublicUserRole } from '../types/auth'

interface AuthContextValue {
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

const AuthContext = createContext<AuthContextValue | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [firebaseUser, setFirebaseUser] = useState<FirebaseUser | null>(null)
  const [backendUser, setBackendUser] = useState<BackendUser | null>(null)
  const [loading, setLoading] = useState<boolean>(!firebaseConfigError)
  const [syncingBackend, setSyncingBackend] = useState<boolean>(false)
  const [needsOnboarding, setNeedsOnboarding] = useState<boolean>(false)
  const [accountError, setAccountError] = useState<string | null>(null)

  const syncBackend = useCallback(async (user: FirebaseUser, forceRefresh = false) => {
    if (!user.emailVerified) {
      setBackendUser(null)
      setNeedsOnboarding(false)
      setAccountError(null)
      return
    }

    setSyncingBackend(true)
    setAccountError(null)
    try {
      const idToken = await getFreshIdToken(user, forceRefresh)
      const me = await fetchCurrentBackendUser(idToken)
      setBackendUser(me)
      setNeedsOnboarding(false)
    } catch (error) {
      if (error instanceof ApiError && error.status === 404) {
        setBackendUser(null)
        setNeedsOnboarding(true)
      } else if (error instanceof ApiError) {
        setBackendUser(null)
        setNeedsOnboarding(false)
        setAccountError(error.message)
      } else {
        setBackendUser(null)
        setNeedsOnboarding(false)
        setAccountError('Could not connect to the Shiftaro API.')
      }
    } finally {
      setSyncingBackend(false)
    }
  }, [])

  useEffect(() => {
    if (firebaseConfigError) {
      setLoading(false)
      return
    }

    const auth = getFirebaseAuth()
    const unsubscribe = onAuthStateChanged(auth, async (user) => {
      setFirebaseUser(user)
      if (!user) {
        setBackendUser(null)
        setNeedsOnboarding(false)
        setAccountError(null)
        setLoading(false)
        return
      }
      await syncBackend(user, false)
      setLoading(false)
    })

    return unsubscribe
  }, [syncBackend])

  const register = useCallback(async (email: string, password: string) => {
    const user = await registerWithFirebase(email, password)
    setFirebaseUser(user)
    setBackendUser(null)
    setNeedsOnboarding(false)
    setAccountError(null)
  }, [])

  const login = useCallback(
    async (email: string, password: string) => {
      const user = await loginWithFirebase(email, password)
      setFirebaseUser(user)
      await syncBackend(user, false)
    },
    [syncBackend],
  )

  const logout = useCallback(async () => {
    await logoutFromFirebase()
    setFirebaseUser(null)
    setBackendUser(null)
    setNeedsOnboarding(false)
    setAccountError(null)
  }, [])

  const sendReset = useCallback(async (email: string) => {
    await requestPasswordReset(email)
  }, [])

  const resendVerificationEmail = useCallback(async () => {
    if (!firebaseUser) {
      throw new Error('Sign in to resend the verification email.')
    }
    await resendVerification(firebaseUser)
  }, [firebaseUser])

  const checkVerification = useCallback(async (): Promise<boolean> => {
    if (!firebaseUser) {
      return false
    }
    const { emailVerified } = await refreshVerificationStatus(firebaseUser)
    const auth = getFirebaseAuth()
    const current = auth.currentUser ?? firebaseUser
    setFirebaseUser(current)
    if (emailVerified) {
      await syncBackend(current, true)
    }
    return emailVerified
  }, [firebaseUser, syncBackend])

  const completeOnboarding = useCallback(
    async (role: PublicUserRole): Promise<BackendUser> => {
      if (!firebaseUser) {
        throw new Error('You must be signed in to complete setup.')
      }
      const idToken = await getFreshIdToken(firebaseUser, true)
      const user = await onboardBackendUser(idToken, role)
      setBackendUser(user)
      setNeedsOnboarding(false)
      setAccountError(null)
      return user
    },
    [firebaseUser],
  )

  const refreshBackendUser = useCallback(async () => {
    if (!firebaseUser) {
      return
    }
    await syncBackend(firebaseUser, true)
  }, [firebaseUser, syncBackend])

  return (
    <AuthContext.Provider
      value={{
        firebaseUser,
        backendUser,
        loading,
        syncingBackend,
        needsOnboarding,
        accountError,
        configError: firebaseConfigError,
        register,
        login,
        logout,
        sendReset,
        resendVerificationEmail,
        checkVerification,
        completeOnboarding,
        refreshBackendUser,
      }}
    >
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth(): AuthContextValue {
  const context = useContext(AuthContext)
  if (!context) {
    throw new Error('useAuth must be used inside an AuthProvider')
  }
  return context
}
