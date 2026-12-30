import { useState } from 'react'
import { Outlet } from 'react-router-dom'
import { Sidebar } from '../components/layout/Sidebar'
import { TopNav } from '../components/layout/TopNav'
import { useTranslation } from 'react-i18next'

export function AdminLayout() {
  const { t } = useTranslation()
  const [open, setOpen] = useState(false)
  const navItems = [
    { label: t('overview'), path: '/admin' },
    { label: t('users'), path: '/admin/users' },
    { label: t('patients'), path: '/admin/users' },
    { label: t('doctors'), path: '/admin/doctors' },
    { label: t('doctorVerification'), path: '/admin/verifications' },
    { label: t('patientAssignments'), path: '/admin/assignments' },
    { label: t('operationalAnalytics'), path: '/admin/analytics' },
    { label: t('operationalPriorities'), path: '/admin/operational-priorities' },
    { label: t('populationHealth'), path: '/admin/population-health' },
    { label: t('auditEvents'), path: '/admin/audit' },
    { label: t('settings'), path: '/admin/settings' },
  ]
  return (
    <div className="flex min-h-screen bg-[var(--cb-bg)]">
      <Sidebar items={navItems} title={t('appName')} open={open} onClose={() => setOpen(false)} />
      <div className="flex min-w-0 flex-1 flex-col md:ml-0">
        <TopNav title={t('admin.overviewTitle')} onMenuClick={() => setOpen(true)} />
        <main className="min-w-0 flex-1">
          <div className="mx-auto w-full max-w-[var(--cb-container-xl)] px-4 py-6 sm:px-6">
            <Outlet />
          </div>
        </main>
      </div>
    </div>
  )
}

export default AdminLayout
