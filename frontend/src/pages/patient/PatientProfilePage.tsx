import { useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { api } from '../../services/apiClient'
import { PageContainer } from '../../components/layout/PageContainer'
import { PageHeader } from '../../components/layout/PageHeader'
import { ProfilePanel } from '../../components/data-display/ProfilePanel'
import { Button } from '../../components/common/Button'
import { TextInput } from '../../components/forms/TextInput'

interface PatientProfile {
  id: string
  full_name: string | null
  contact_phone: string | null
  address: string | null
  user_id: string
  email: string
  role: string
  status: string
  email_verified: boolean
}

export function PatientProfilePage() {
  const { t } = useTranslation()
  const [profile, setProfile] = useState<PatientProfile | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [editing, setEditing] = useState(false)
  const [fullName, setFullName] = useState('')
  const [contactPhone, setContactPhone] = useState('')
  const [address, setAddress] = useState('')
  const [saving, setSaving] = useState(false)

  useEffect(() => {
    async function load() {
      try {
        setLoading(true)
        setError(null)
        const data = await api.get<PatientProfile>('/api/v1/patients/me')
        setProfile(data)
        setFullName(data.full_name || '')
        setContactPhone(data.contact_phone || '')
        setAddress(data.address || '')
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
      const updated = await api.patch<PatientProfile>('/api/v1/patients/me', {
        full_name: fullName,
        contact_phone: contactPhone,
        address: address,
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
        <PageHeader title={t('patient.myProfile')} />
        <p className="text-sm text-[var(--cb-text-muted)]">{t('loading')}</p>
      </PageContainer>
    )
  }

  if (error) {
    return (
      <PageContainer>
        <PageHeader title={t('patient.myProfile')} />
        <p className="text-sm text-[var(--cb-error)]">{error}</p>
      </PageContainer>
    )
  }

  return (
    <PageContainer>
      <PageHeader
        title={t('patient.myProfile')}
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
            label={t('patient.contactDetails')}
            value={contactPhone}
            onChange={(e) => setContactPhone(e.target.value)}
          />
          <TextInput label="Address" value={address} onChange={(e) => setAddress(e.target.value)} />
        </div>
      ) : (
        <ProfilePanel
          title={t('patient.myProfile')}
          fields={[
            { label: t('auth.fullName'), value: profile?.full_name || t('na') },
            { label: t('auth.email'), value: profile?.email || t('na') },
            { label: t('patient.contactDetails'), value: profile?.contact_phone || t('na') },
            { label: 'Address', value: profile?.address || t('na') },
            { label: t('auth.role'), value: t('patient') },
          ]}
        />
      )}
    </PageContainer>
  )
}

export default PatientProfilePage
