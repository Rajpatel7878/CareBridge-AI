import { Suspense, lazy } from 'react'
import { Route, Routes } from 'react-router-dom'

import PublicLayout from './layouts/PublicLayout'
import PatientLayout from './layouts/PatientLayout'
import DoctorLayout from './layouts/DoctorLayout'
import AdminLayout from './layouts/AdminLayout'
import NotFound from './pages/NotFound'
import { ProtectedRoute } from './components/auth/ProtectedRoute'

const HomePage = lazy(() => import('./pages/HomePage'))
const AboutPage = lazy(() => import('./pages/AboutPage'))
const FeaturesPage = lazy(() => import('./pages/FeaturesPage'))
const HowItWorksPage = lazy(() => import('./pages/HowItWorksPage'))
const ContactPage = lazy(() => import('./pages/ContactPage'))
const LoginPage = lazy(() => import('./pages/Auth/LoginPage'))
const RegisterPage = lazy(() => import('./pages/Auth/RegisterPage'))

const PatientOverviewPage = lazy(() => import('./pages/patient/PatientOverviewPage'))
const PatientProfilePage = lazy(() => import('./pages/patient/PatientProfilePage'))
const PatientReportsPage = lazy(() => import('./pages/patient/PatientReportsPage'))
const PatientAppointmentsPage = lazy(() => import('./pages/patient/PatientAppointmentsPage'))
const PatientReferralsPage = lazy(() => import('./pages/patient/PatientReferralsPage'))
const PatientFollowUpsPage = lazy(() => import('./pages/patient/PatientFollowUpsPage'))
const PatientNotificationsPage = lazy(() => import('./pages/patient/PatientNotificationsPage'))
const PatientSettingsPage = lazy(() => import('./pages/patient/PatientSettingsPage'))

const DoctorOverviewPage = lazy(() => import('./pages/doctor/DoctorOverviewPage'))
const DoctorPatientsPage = lazy(() => import('./pages/doctor/DoctorPatientsPage'))
const DoctorReportsPage = lazy(() => import('./pages/doctor/DoctorReportsPage'))
const DoctorAppointmentsPage = lazy(() => import('./pages/doctor/DoctorAppointmentsPage'))
const DoctorReferralsPage = lazy(() => import('./pages/doctor/DoctorReferralsPage'))
const DoctorFollowUpsPage = lazy(() => import('./pages/doctor/DoctorFollowUpsPage'))
const DoctorNotificationsPage = lazy(() => import('./pages/doctor/DoctorNotificationsPage'))
const DoctorProfilePage = lazy(() => import('./pages/doctor/DoctorProfilePage'))
const DoctorSettingsPage = lazy(() => import('./pages/doctor/DoctorSettingsPage'))
const DoctorPrioritiesPage = lazy(() => import('./pages/doctor/DoctorPrioritiesPage'))

const AdminOverviewPage = lazy(() => import('./pages/admin/AdminOverviewPage'))
const AdminUsersPage = lazy(() => import('./pages/admin/AdminUsersPage'))
const AdminDoctorsPage = lazy(() => import('./pages/admin/AdminDoctorsPage'))
const AdminVerificationsPage = lazy(() => import('./pages/admin/AdminVerificationsPage'))
const AdminAssignmentsPage = lazy(() => import('./pages/admin/AdminAssignmentsPage'))
const AdminAnalyticsPage = lazy(() => import('./pages/admin/AdminAnalyticsPage'))
const AdminAuditPage = lazy(() => import('./pages/admin/AdminAuditPage'))
const AdminSettingsPage = lazy(() => import('./pages/admin/AdminSettingsPage'))
const AdminOperationalPrioritiesPage = lazy(
  () => import('./pages/admin/AdminOperationalPrioritiesPage'),
)
const AdminPopulationHealthPage = lazy(() => import('./pages/admin/AdminPopulationHealthPage'))

function App() {
  return (
    <Suspense
      fallback={
        <div className="p-8 text-center text-sm text-[var(--cb-text-muted)]">Loading...</div>
      }
    >
      <Routes>
        <Route element={<PublicLayout />}>
          <Route path="/" element={<HomePage />} />
          <Route path="/about" element={<AboutPage />} />
          <Route path="/features" element={<FeaturesPage />} />
          <Route path="/how-it-works" element={<HowItWorksPage />} />
          <Route path="/contact" element={<ContactPage />} />
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />
        </Route>

        <Route element={<ProtectedRoute allowedRoles={['patient']} />}>
          <Route element={<PatientLayout />}>
            <Route path="/patient" element={<PatientOverviewPage />} />
            <Route path="/patient/profile" element={<PatientProfilePage />} />
            <Route path="/patient/reports" element={<PatientReportsPage />} />
            <Route path="/patient/appointments" element={<PatientAppointmentsPage />} />
            <Route path="/patient/referrals" element={<PatientReferralsPage />} />
            <Route path="/patient/follow-ups" element={<PatientFollowUpsPage />} />
            <Route path="/patient/notifications" element={<PatientNotificationsPage />} />
            <Route path="/patient/settings" element={<PatientSettingsPage />} />
          </Route>
        </Route>

        <Route element={<ProtectedRoute allowedRoles={['doctor']} />}>
          <Route element={<DoctorLayout />}>
            <Route path="/doctor" element={<DoctorOverviewPage />} />
            <Route path="/doctor/patients" element={<DoctorPatientsPage />} />
            <Route path="/doctor/reports" element={<DoctorReportsPage />} />
            <Route path="/doctor/appointments" element={<DoctorAppointmentsPage />} />
            <Route path="/doctor/referrals" element={<DoctorReferralsPage />} />
            <Route path="/doctor/follow-ups" element={<DoctorFollowUpsPage />} />
            <Route path="/doctor/priorities" element={<DoctorPrioritiesPage />} />
            <Route path="/doctor/notifications" element={<DoctorNotificationsPage />} />
            <Route path="/doctor/profile" element={<DoctorProfilePage />} />
            <Route path="/doctor/settings" element={<DoctorSettingsPage />} />
          </Route>
        </Route>

        <Route element={<ProtectedRoute allowedRoles={['admin']} />}>
          <Route element={<AdminLayout />}>
            <Route path="/admin" element={<AdminOverviewPage />} />
            <Route path="/admin/users" element={<AdminUsersPage />} />
            <Route path="/admin/doctors" element={<AdminDoctorsPage />} />
            <Route path="/admin/verifications" element={<AdminVerificationsPage />} />
            <Route path="/admin/assignments" element={<AdminAssignmentsPage />} />
            <Route path="/admin/analytics" element={<AdminAnalyticsPage />} />
            <Route
              path="/admin/operational-priorities"
              element={<AdminOperationalPrioritiesPage />}
            />
            <Route path="/admin/population-health" element={<AdminPopulationHealthPage />} />
            <Route path="/admin/audit" element={<AdminAuditPage />} />
            <Route path="/admin/settings" element={<AdminSettingsPage />} />
          </Route>
        </Route>

        <Route path="*" element={<NotFound />} />
      </Routes>
    </Suspense>
  )
}

export default App
