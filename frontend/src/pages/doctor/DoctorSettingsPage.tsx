import { useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { api } from '../../services/apiClient'
import { PageContainer } from '../../components/layout/PageContainer'
import { PageHeader } from '../../components/layout/PageHeader'
import { Button } from '../../components/common/Button'
import { TextInput } from '../../components/forms/TextInput'

interface DoctorProfile {
  id: string
  full_name: string | null
  user_id: string
  verification_status: string
  specialization: string | null
  license_number: string | null
  email: string
  role: string
  status: string
}

export function DoctorSettingsPage() {
  const { t } = useTranslation()
  const [profile, setProfile] = useState<DoctorProfile | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [fullName, setFullName] = useState('')
  const [specialization, setSpecialization] = useState('')
  const [licenseNumber, setLicenseNumber] = useState('')
  const [saving, setSaving] = useState(false)
  const [success, setSuccess] = useState<string | null>(null)

  useEffect(() => {
    async function load() {
      try {
        setLoading(true)
        setError(null)
        const data = await api.get<DoctorProfile>('/api/v1/doctors/me')
        setProfile(data)
        setFullName(data.full_name || '')
        setSpecialization(data.specialization || '')
        setLicenseNumber(data.license_number || '')
      } catch {
        setError(t('error'))
      } finally {
        setLoading(false)
      }
    }
    load()
  }, [t])

  async function handleSave() {
    // basic validation
    if (!fullName.trim()) {
      setError(t('forms.required'))
      return
    }
    try {
      setSaving(true)
      setError(null)
      setSuccess(null)
      const updated = await api.patch<DoctorProfile>('/api/v1/doctors/me', {
        full_name: fullName,
        specialization: specialization,
        license_number: licenseNumber,
      })
      setProfile(updated)
      setSuccess(t('success'))
    } catch {
      setError(t('error'))
    } finally {
      setSaving(false)
    }
  }

  if (loading) {
    return (
      <PageContainer>
        <PageHeader title={t('settings')} />
        <p className="text-sm text-[var(--cb-text-muted)]">{t('loading')}</p>
      </PageContainer>
    )
  }

  return (
    <PageContainer>
      <PageHeader title={t('settings')} />
      {error && <p className="text-sm text-[var(--cb-error)] mb-3">{error}</p>}
      {success && <p className="text-sm text-[var(--cb-success)] mb-3">{success}</p>}
      <div className="space-y-4 max-w-md">
        <TextInput
          label={t('auth.fullName')}
          value={fullName}
          onChange={(e) => setFullName(e.target.value)}
        />
        <TextInput
          label="Specialization"
          value={specialization}
          onChange={(e) => setSpecialization(e.target.value)}
        />
        <TextInput
          label="License Number"
          value={licenseNumber}
          onChange={(e) => setLicenseNumber(e.target.value)}
        />
        <p className="text-xs text-[var(--cb-text-muted)]">
          {t('verificationStatus.verified')}: {profile?.verification_status}
        </p>
        <Button variant="primary" onClick={handleSave} disabled={saving}>
          {saving ? t('auth.submitting') : t('save')}
        </Button>
      </div>
    </PageContainer>
  )
}

export default DoctorSettingsPage
