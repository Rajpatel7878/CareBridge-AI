import { Link } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { PageContainer } from '../components/layout/PageContainer'
import { Button } from '../components/common/Button'

export function NotFound() {
  const { t } = useTranslation()
  return (
    <PageContainer>
      <div className="flex flex-col items-center justify-center py-20 text-center">
        <h1 className="text-4xl font-bold text-[var(--cb-text)]">{t('notFound.title')}</h1>
        <p className="mt-2 text-sm text-[var(--cb-text-muted)]">{t('notFound.description')}</p>
        <Link to="/" className="mt-6">
          <Button>{t('notFound.backHome')}</Button>
        </Link>
      </div>
    </PageContainer>
  )
}

export default NotFound
