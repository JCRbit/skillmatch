import { Navigate, Route, Routes } from 'react-router-dom'
import { AppShell } from './components/AppShell'
import { ProtectedRoute } from './components/ProtectedRoute'
import { CompanyDashboardPage } from './pages/CompanyDashboardPage'
import { HomePage } from './pages/HomePage'
import { HowItWorksPage } from './pages/HowItWorksPage'
import { InterviewPage } from './pages/InterviewPage'
import { LoginPage } from './pages/LoginPage'
import { ProjectsPage } from './pages/ProjectsPage'
import { RegisterPage } from './pages/RegisterPage'
import { ForgotPasswordPage } from './pages/ForgotPasswordPage'
import { ResetPasswordPage } from './pages/ResetPasswordPage'
import { VerifyEmailPage } from './pages/VerifyEmailPage'
import { TalentDashboardPage } from './pages/TalentDashboardPage'

export function App() {
  return (
    <Routes>
      <Route element={<AppShell />}>
        <Route index element={<HomePage />} />
        <Route path="como-funciona" element={<HowItWorksPage />} />
        <Route path="login" element={<LoginPage />} />
        <Route path="register" element={<RegisterPage />} />
          <Route path="forgot-password" element={<ForgotPasswordPage />} />
          <Route path="reset-password" element={<ResetPasswordPage />} />
          <Route path="verify-email" element={<VerifyEmailPage />} />
        <Route
          path="talento"
          element={
            <ProtectedRoute allowedRoles={['talento']}>
              <TalentDashboardPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="talento/proyectos"
          element={
            <ProtectedRoute allowedRoles={['talento']}>
              <ProjectsPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="talento/entrevista"
          element={
            <ProtectedRoute allowedRoles={['talento']}>
              <InterviewPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="empresa"
          element={
            <ProtectedRoute allowedRoles={['empresa']}>
              <CompanyDashboardPage />
            </ProtectedRoute>
          }
        />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Route>
    </Routes>
  )
}
