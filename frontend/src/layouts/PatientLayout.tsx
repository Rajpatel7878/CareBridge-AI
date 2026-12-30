import { useState } from 'react'
import { Outlet } from 'react-router-dom'
import { Sidebar } from '../components/layout/Sidebar'
import { TopNav } from '../components/layout/TopNav'
import { useTranslation } from 'react-i18next'

export function PatientLayout() {
  const { t } = useTranslation()
  const [open, setOpen] = useState(false)
  const navItems = [
    { label: t('overview'), path: '/patient' },
    { label: t('profile'), path: '/patient/profile' },
    { label: t('reports'), path: '/patient/reports' },
    { label: t('appointments'), path: '/patient/appointments' },
    { label: t('referrals'), path: '/patient/referrals' },
    { label: t('followUps'), path: '/patient/follow-ups' },
    { label: t('notifications'), path: '/patient/notifications' },
    { label: t('settings'), path: '/patient/settings' },
  ]
  return (
    <div className="flex min-h-screen bg-[var(--cb-bg)]">
      <Sidebar items={navItems} title={t('appName')} open={open} onClose={() => setOpen(false)} />
      <div className="flex min-w-0 flex-1 flex-col md:ml-0">
        <TopNav title={t('patient.overviewTitle')} onMenuClick={() => setOpen(true)} />
        <main className="flex-1">
          <div className="mx-auto w-full max-w-[var(--cb-container-xl)] px-4 py-6 sm:px-6">
            <Outlet />
          </div>
        </main>
      </div>
    </div>
  )
}

export default PatientLayout
