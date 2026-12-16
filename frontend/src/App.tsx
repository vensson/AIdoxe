import React from 'react'
import { Navigate, Route, Routes } from 'react-router-dom'
import { useAuth } from './contexts/AuthContext'
import { DashboardLayout } from './layouts/DashboardLayout'
import { LoginPage } from './pages/LoginPage'
import { DashboardPage } from './pages/DashboardPage'
import { CameraMonitorPage } from './pages/CameraMonitorPage'
import { VehicleEntryPage } from './pages/VehicleEntryPage'
import { VehicleExitPage } from './pages/VehicleExitPage'
import { ParkingMapPage } from './pages/ParkingMapPage'
import { VehiclesPage } from './pages/VehiclesPage'
import { SessionsPage } from './pages/SessionsPage'
import { PricingPage } from './pages/PricingPage'
import { PaymentsPage } from './pages/PaymentsPage'
import { ReportsPage } from './pages/ReportsPage'
import { CamerasPage } from './pages/CamerasPage'
import { StaffPage } from './pages/StaffPage'
import { RecognitionHistoryPage } from './pages/RecognitionHistoryPage'
import { AuditLogsPage } from './pages/AuditLogsPage'
import { SettingsPage } from './pages/SettingsPage'
import { ProfilePage } from './pages/ProfilePage'
import { UserRole } from './types'

const ProtectedRoute: React.FC<{ children: React.ReactNode; roles?: UserRole[] }> = ({
  children,
  roles,
}) => {
  const { user, loading, hasRole } = useAuth()
  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-50 dark:bg-slate-950">
        <div className="text-center space-y-2">
          <div className="w-8 h-8 border-4 border-brand-600 border-t-transparent rounded-full animate-spin mx-auto" />
          <p className="text-sm text-slate-500">Đang tải SmartParking AI...</p>
        </div>
      </div>
    )
  }
  if (!user) return <Navigate to="/login" replace />
  if (roles && !hasRole(roles)) return <Navigate to="/" replace />
  return <>{children}</>
}

export default function App() {
  const { user } = useAuth()

  return (
    <Routes>
      <Route path="/login" element={user ? <Navigate to="/" replace /> : <LoginPage />} />
      <Route
        path="/"
        element={
          <ProtectedRoute>
            <DashboardLayout />
          </ProtectedRoute>
        }
      >
        <Route index element={<DashboardPage />} />
        <Route path="camera-monitor" element={<CameraMonitorPage />} />
        <Route path="entry" element={<VehicleEntryPage />} />
        <Route path="exit" element={<VehicleExitPage />} />
        <Route path="parking-map" element={<ParkingMapPage />} />
        <Route path="vehicles" element={<VehiclesPage />} />
        <Route path="sessions" element={<SessionsPage />} />
        <Route path="pricing" element={<PricingPage />} />
        <Route path="payments" element={<PaymentsPage />} />
        <Route path="reports" element={<ReportsPage />} />
        <Route path="recognition-history" element={<RecognitionHistoryPage />} />
        <Route path="profile" element={<ProfilePage />} />
        <Route
          path="cameras"
          element={
            <ProtectedRoute roles={['ADMIN', 'MANAGER']}>
              <CamerasPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="staff"
          element={
            <ProtectedRoute roles={['ADMIN', 'MANAGER']}>
              <StaffPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="audit-logs"
          element={
            <ProtectedRoute roles={['ADMIN', 'MANAGER']}>
              <AuditLogsPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="settings"
          element={
            <ProtectedRoute roles={['ADMIN', 'MANAGER']}>
              <SettingsPage />
            </ProtectedRoute>
          }
        />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}

