import { initializeApp, getApps, getApp, type FirebaseApp } from 'firebase/app'
import { connectAuthEmulator, getAuth, type Auth } from 'firebase/auth'

const requestedEmulator = import.meta.env.VITE_USE_FIREBASE_EMULATOR === 'true'
const useEmulator = import.meta.env.DEV && requestedEmulator

const emulatorUrl = (
  import.meta.env.VITE_FIREBASE_AUTH_EMULATOR_URL || 'http://127.0.0.1:9099'
).trim()

function isLocalhostUrl(rawUrl: string): boolean {
  try {
    const parsed = new URL(rawUrl)
    return (
      parsed.protocol === 'http:' &&
      (parsed.hostname === '127.0.0.1' || parsed.hostname === 'localhost')
    )
  } catch {
    return false
  }
}

const rawProjectId = (import.meta.env.VITE_FIREBASE_PROJECT_ID || '').trim()

const firebaseConfig = useEmulator
  ? {
      // Never read real API keys or domains from web/.env.local in demo mode.
      apiKey: 'demo-api-key',
      authDomain: 'demo-shiftaro.firebaseapp.com',
      projectId: 'demo-shiftaro',
      appId: 'demo-app-id',
    }
  : {
      apiKey: import.meta.env.VITE_FIREBASE_API_KEY,
      authDomain: import.meta.env.VITE_FIREBASE_AUTH_DOMAIN,
      projectId: import.meta.env.VITE_FIREBASE_PROJECT_ID,
      storageBucket: import.meta.env.VITE_FIREBASE_STORAGE_BUCKET,
      messagingSenderId: import.meta.env.VITE_FIREBASE_MESSAGING_SENDER_ID,
      appId: import.meta.env.VITE_FIREBASE_APP_ID,
    }

const requiredKeys = [
  ['VITE_FIREBASE_API_KEY', firebaseConfig.apiKey],
  ['VITE_FIREBASE_AUTH_DOMAIN', firebaseConfig.authDomain],
  ['VITE_FIREBASE_PROJECT_ID', firebaseConfig.projectId],
  ['VITE_FIREBASE_APP_ID', firebaseConfig.appId],
] as const

const missingKeys = requiredKeys
  .filter(([, value]) => !value)
  .map(([key]) => key)

export const firebaseConfigError: string | null = requestedEmulator && !import.meta.env.DEV
  ? 'Firebase Emulator mode cannot be enabled in a production build.'
  : useEmulator && rawProjectId !== '' && rawProjectId !== 'demo-shiftaro'
    ? 'Firebase Emulator mode requires VITE_FIREBASE_PROJECT_ID=demo-shiftaro.'
    : useEmulator && !isLocalhostUrl(emulatorUrl)
      ? 'Firebase Emulator URL must use http://127.0.0.1 or http://localhost.'
      : missingKeys.length > 0
        ? `Missing Firebase configuration in web/.env.local: ${missingKeys.join(', ')}`
        : null

let cachedApp: FirebaseApp | null = null
let cachedAuth: Auth | null = null
let emulatorConnected = false

export function getFirebaseAuth(): Auth {
  if (firebaseConfigError) {
    throw new Error(firebaseConfigError)
  }
  if (!cachedApp) {
    cachedApp = getApps().length > 0 ? getApp() : initializeApp(firebaseConfig)
  }
  if (!cachedAuth) {
    cachedAuth = getAuth(cachedApp)
  }
  if (useEmulator && !emulatorConnected) {
    connectAuthEmulator(cachedAuth, emulatorUrl)
    emulatorConnected = true
  }
  return cachedAuth
}
