import {
  createUserWithEmailAndPassword,
  reload,
  sendEmailVerification,
  sendPasswordResetEmail,
  signInWithEmailAndPassword,
  signOut,
  type User as FirebaseUser,
} from 'firebase/auth'
import { getFirebaseAuth } from '../config/firebase'

export async function registerWithFirebase(
  email: string,
  password: string,
): Promise<FirebaseUser> {
  const auth = getFirebaseAuth()
  const credential = await createUserWithEmailAndPassword(auth, email.trim(), password)
  await sendEmailVerification(credential.user)
  return credential.user
}

export async function loginWithFirebase(
  email: string,
  password: string,
): Promise<FirebaseUser> {
  const auth = getFirebaseAuth()
  const credential = await signInWithEmailAndPassword(auth, email.trim(), password)
  return credential.user
}

export async function resendVerification(user: FirebaseUser): Promise<void> {
  await sendEmailVerification(user)
}

export async function refreshVerificationStatus(user: FirebaseUser): Promise<{
  emailVerified: boolean
  idToken: string | null
}> {
  await reload(user)
  const auth = getFirebaseAuth()
  const current = auth.currentUser ?? user
  if (!current.emailVerified) {
    return { emailVerified: false, idToken: null }
  }
  const idToken = await current.getIdToken(true)
  return { emailVerified: true, idToken }
}

export async function requestPasswordReset(email: string): Promise<void> {
  const auth = getFirebaseAuth()
  await sendPasswordResetEmail(auth, email.trim())
}

export async function logoutFromFirebase(): Promise<void> {
  const auth = getFirebaseAuth()
  await signOut(auth)
}

export async function getFreshIdToken(
  user: FirebaseUser,
  forceRefresh = false,
): Promise<string> {
  return user.getIdToken(forceRefresh)
}

export function getAuthErrorMessage(error: unknown): string {
  if (typeof error === 'object' && error !== null && 'code' in error) {
    const code = String((error as { code: unknown }).code)
    switch (code) {
      case 'auth/invalid-credential':
      case 'auth/wrong-password':
      case 'auth/user-not-found':
        return 'Incorrect email or password.'
      case 'auth/email-already-in-use':
        return 'An account with this email already exists.'
      case 'auth/invalid-email':
        return 'Enter a valid email address.'
      case 'auth/weak-password':
        return 'Password does not meet security requirements.'
      case 'auth/too-many-requests':
        return 'Too many attempts. Please wait a moment and try again.'
      case 'auth/network-request-failed':
        return 'Network error. Check your connection and try again.'
      case 'auth/user-disabled':
        return 'This account has been disabled.'
      default:
        return 'Authentication failed. Please try again.'
    }
  }
  if (error instanceof Error) {
    return error.message
  }
  return 'Something went wrong. Please try again.'
}
