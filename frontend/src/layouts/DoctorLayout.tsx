import { useState } from 'react'
import { Outlet } from 'react-router-dom'
import { Sidebar } from '../components/layout/Sidebar'
import { TopNav } from '../components/layout/TopNav'
import { useTranslation } from 'react-i18next'

export function DoctorLayout() {
  const { t } = useTranslation()
  const [open, setOpen] = useState(false)
  const navItems = [
    { label: t('overview'), path: '/doctor' },
    { label: t('assignedPatients'), path: '/doctor/patients' },
    { label: t('reportReviews'), path: '/doctor/reports' },
    { label: t('appointments'), path: '/doctor/appointments' },
    { label: t('referrals'), path: '/doctor/referrals' },
    { label: t('followUps'), path: '/doctor/follow-ups' },
    { label: t('operationalPriorities'), path: '/doctor/priorities' },
    { label: t('notifications'), path: '/doctor/notifications' },
    { label: t('profile'), path: '/doctor/profile' },
    { label: t('settings'), path: '/doctor/settings' },
  ]
  return (
    <div className="flex min-h-screen bg-[var(--cb-bg)]">
      <Sidebar items={navItems} title={t('appName')} open={open} onClose={() => setOpen(false)} />
      <div className="flex min-w-0 flex-1 flex-col md:ml-0">
        <TopNav title={t('doctor.overviewTitle')} onMenuClick={() => setOpen(true)} />
        <main className="flex-1">
          <div className="mx-auto w-full max-w-[var(--cb-container-xl)] px-4 py-6 sm:px-6">
            <Outlet />
          </div>
        </main>
      </div>
    </div>
  )
}

export default DoctorLayout
