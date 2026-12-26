import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '../../context/AuthContext'
import { useTranslation } from 'react-i18next'
import { PageContainer } from '../../components/layout/PageContainer'
import { PageHeader } from '../../components/layout/PageHeader'
import { Card } from '../../components/common/Card'
import { TextInput } from '../../components/forms/TextInput'
import { PasswordInput } from '../../components/forms/PasswordInput'
import { Button } from '../../components/common/Button'
import { FormError } from '../../components/forms/FormError'

export function LoginPage() {
  const { t } = useTranslation()
  const navigate = useNavigate()
  const { user, login, loading, error } = useAuth()
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')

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

  async function submit(e: React.FormEvent) {
    e.preventDefault()
    await login(email, password)
    // If login succeeded, redirect to role home
    // AuthContext handles error; check via error state after await
  }

  // After login, redirect based on user role
  // Use an effect instead
  return (
    <PageContainer>
      <PageHeader title={t('auth.loginTitle')} />
      <Card>
        <FormError message={error ?? ''} />
        <form onSubmit={submit} className="mt-4 space-y-4">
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
            autoComplete="current-password"
            required
          />
          <Button type="submit" className="w-full" disabled={loading}>
            {loading ? t('auth.submitting') : t('auth.submitLogin')}
          </Button>
        </form>
        <p className="mt-4 text-sm text-[var(--cb-text-muted)]">
          {t('auth.noAccount')}{' '}
          <a href="/register" className="text-[var(--cb-primary)]">
            {t('register')}
          </a>
        </p>
      </Card>
    </PageContainer>
  )
}

export default LoginPage
