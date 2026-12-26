import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '../../context/AuthContext'
import { useTranslation } from 'react-i18next'
import { PageContainer } from '../../components/layout/PageContainer'
import { PageHeader } from '../../components/layout/PageHeader'
import { Card } from '../../components/common/Card'
import { TextInput } from '../../components/forms/TextInput'
import { PasswordInput } from '../../components/forms/PasswordInput'
import { Select } from '../../components/forms/Select'
import { Button } from '../../components/common/Button'
import { FormError } from '../../components/forms/FormError'

export function RegisterPage() {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const { user, register, loading, error } = useAuth()
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [confirm, setConfirm] = useState('')
  const [role, setRole] = useState('patient')
  const [localError, setLocalError] = useState('')

  useEffect(() => {
    if (user) {
      const homeMap: Record<string, string> = {
        patient: '/patient',
        doctor: '/doctor',
        admin: '/admin',
      }
      navigate(homeMap[user.role] ?? '/')
    }
  }, [user, navigate])

  function validate(): string | null {
    const trimmedEmail = email.trim().toLowerCase()
    if (!trimmedEmail) {
      return t('auth.emailRequired')
    }
    // Basic email format validation consistent with backend EmailStr
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(trimmedEmail)) {
      return t('auth.invalidEmail')
    }
    if (password.length < 8) {
      return t('auth.passwordTooShort')
    }
    if (password.length > 128) {
      return t('auth.passwordTooLong')
    }
    if (password !== confirm) {
      return t('forms.passwordMismatch')
    }
    if (role !== 'patient' && role !== 'doctor') {
      return t('auth.invalidRole')
    }
    return null
  }

  async function submit(e: React.FormEvent) {
    e.preventDefault()
    setLocalError('')
    const validationError = validate()
    if (validationError) {
      setLocalError(validationError)
      return
    }
    await register(email.trim().toLowerCase(), password, name.trim() || undefined, role)
  }

  return (
    <PageContainer>
      <PageHeader title={t('auth.registerTitle')} />
      <Card>
        <FormError message={localError || error || ''} />
        <form onSubmit={submit} className="mt-4 space-y-4">
          <TextInput
            label={t('auth.fullName')}
            value={name}
            onChange={(e) => setName(e.target.value)}
          />
          <TextInput
            label={t('auth.email')}
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            type="email"
            required
          />
          <PasswordInput
            label={t('auth.password')}
            value={password}
            onChange={setPassword}
            required
          />
          <PasswordInput
            label={t('auth.confirmPassword')}
            value={confirm}
            onChange={setConfirm}
            required
          />
          <Select
            label={t('auth.role')}
            value={role}
            onChange={(e) => setRole(e.target.value)}
            options={[
              { value: 'patient', label: t('patient') },
              { value: 'doctor', label: t('doctor') },
            ]}
          />
          <Button type="submit" className="w-full" disabled={loading}>
            {loading ? t('auth.submitting') : t('auth.submitRegister')}
          </Button>
        </form>
      </Card>
    </PageContainer>
  )
}

export default RegisterPage
