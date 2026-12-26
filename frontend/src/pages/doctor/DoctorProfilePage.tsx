import { useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { api } from '../../services/apiClient'
import { PageContainer } from '../../components/layout/PageContainer'
import { PageHeader } from '../../components/layout/PageHeader'
import { ProfilePanel } from '../../components/data-display/ProfilePanel'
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

export function DoctorProfilePage() {
  const { t } = useTranslation()
  const [profile, setProfile] = useState<DoctorProfile | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [editing, setEditing] = useState(false)
  const [fullName, setFullName] = useState('')
  const [specialization, setSpecialization] = useState('')
  const [licenseNumber, setLicenseNumber] = useState('')
  const [saving, setSaving] = useState(false)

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
        setError('Failed to load profile')
      } finally {
        setLoading(false)
      }
    }
    load()
  }, [])

  async function handleSave() {
    try {
      setSaving(true)
      const updated = await api.patch<DoctorProfile>('/api/v1/doctors/me', {
        full_name: fullName,
        specialization: specialization,
        license_number: licenseNumber,
      })
      setProfile(updated)
      setEditing(false)
    } catch {
      setError('Failed to save profile')
    } finally {
      setSaving(false)
    }
  }

  if (loading) {
    return (
      <PageContainer>
        <PageHeader title={t('profile')} />
        <p className="text-sm text-[var(--cb-text-muted)]">{t('loading')}</p>
      </PageContainer>
    )
  }

  if (error) {
    return (
      <PageContainer>
        <PageHeader title={t('profile')} />
        <p className="text-sm text-[var(--cb-error)]">{error}</p>
      </PageContainer>
    )
  }

  return (
    <PageContainer>
      <PageHeader
        title={t('profile')}
        actions={
          editing ? (
            <Button variant="primary" onClick={handleSave} disabled={saving}>
              {saving ? t('auth.submitting') : t('save')}
            </Button>
          ) : (
            <Button variant="secondary" onClick={() => setEditing(true)}>
              {t('edit')}
            </Button>
          )
        }
      />
      {editing ? (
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
        </div>
      ) : (
        <ProfilePanel
          title={t('profile')}
          fields={[
            { label: t('auth.fullName'), value: profile?.full_name || t('na') },
            { label: t('auth.email'), value: profile?.email || t('na') },
            { label: 'Specialization', value: profile?.specialization || t('na') },
            { label: 'License Number', value: profile?.license_number || t('na') },
            {
              label: t('verificationStatus.verified'),
              value: profile?.verification_status || t('na'),
            },
            { label: t('auth.role'), value: t('doctor') },
          ]}
        />
      )}
    </PageContainer>
  )
}

export default DoctorProfilePage
