import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import {
  RequireAccount,
  RequireFirebaseUser,
  RequireRole,
  RequireVerified,
} from './components/ProtectedRoute'
import { PublicEntryRoute } from './components/PublicEntryRoute'
import { AuthProvider } from './hooks/AuthProvider'
import { AccountPage } from './pages/AccountPage'
import { ForgotPasswordPage } from './pages/ForgotPasswordPage'
import { LoginPage } from './pages/LoginPage'
import { OnboardPage } from './pages/OnboardPage'
import { RegisterPage } from './pages/RegisterPage'
import { VerifyEmailPage } from './pages/VerifyEmailPage'
import { WorkerJobDetailPage } from './pages/WorkerJobDetailPage'
import { WorkerJobsPage } from './pages/WorkerJobsPage'
import { WorkerProfilePage } from './pages/WorkerProfilePage'

export function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
          <Route path="/forgot-password" element={<ForgotPasswordPage />} />
          <Route
            path="/verify-email"
            element={
              <RequireFirebaseUser>
                <VerifyEmailPage />
              </RequireFirebaseUser>
            }
          />
          <Route
            path="/onboard"
            element={
              <RequireVerified>
                <OnboardPage />
              </RequireVerified>
            }
          />
          <Route
            path="/account"
            element={
              <RequireAccount>
                <AccountPage />
              </RequireAccount>
            }
          />
          <Route
            path="/worker/jobs"
            element={
              <RequireRole allowedRoles={['worker']}>
                <WorkerJobsPage />
              </RequireRole>
            }
          />
          <Route
            path="/worker/jobs/:jobId"
            element={
              <RequireRole allowedRoles={['worker']}>
                <WorkerJobDetailPage />
              </RequireRole>
            }
          />
          <Route
            path="/worker/profile"
            element={
              <RequireRole allowedRoles={['worker']}>
                <WorkerProfilePage />
              </RequireRole>
            }
          />
          <Route path="/" element={<PublicEntryRoute />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  )
}

export default App
