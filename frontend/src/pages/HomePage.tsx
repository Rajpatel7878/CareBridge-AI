import { HeartPulse, FileText, Stethoscope, Calendar, Brain, Building2, Users } from 'lucide-react'
import { Link } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { Button } from '../components/common/Button'
import { Card } from '../components/common/Card'

const featureItems = [
  { icon: FileText, key: 'featurePatientReports', descKey: 'featurePatientReportsDesc' },
  { icon: Stethoscope, key: 'featureDoctorReview', descKey: 'featureDoctorReviewDesc' },
  { icon: Calendar, key: 'featureAppointments', descKey: 'featureAppointmentsDesc' },
  { icon: Brain, key: 'featureAi', descKey: 'featureAiDesc' },
  { icon: Building2, key: 'featureAdmin', descKey: 'featureAdminDesc' },
  { icon: Users, key: 'featurePopulation', descKey: 'featurePopulationDesc' },
]

const steps = ['howStep1', 'howStep2', 'howStep3', 'howStep4', 'howStep5'] as const

export function HomePage() {
  const { t } = useTranslation()
  return (
    <div>
      <section className="mx-auto max-w-[var(--cb-container-xl)] px-4 py-12 sm:px-6 sm:py-20">
        <div className="text-center">
          <div className="mx-auto mb-6 flex h-16 w-16 items-center justify-center rounded-2xl bg-[var(--cb-secondary-light)] text-[var(--cb-secondary)]">
            <HeartPulse className="h-8 w-8" aria-hidden="true" />
          </div>
          <h1 className="text-4xl font-bold tracking-tight text-[var(--cb-text)] sm:text-5xl">
            {t('appName')}
          </h1>
          <p className="mt-3 text-xl font-medium text-[var(--cb-secondary)]">{t('tagline')}</p>
          <p className="mx-auto mt-6 max-w-2xl text-base leading-relaxed text-[var(--cb-text-muted)]">
            {t('public.heroSubtitle')}
          </p>
          <div className="mt-8 flex flex-wrap justify-center gap-3">
            <Link to="/register">
              <Button size="lg">{t('getStarted')}</Button>
            </Link>
            <Link to="/features">
              <Button variant="secondary" size="lg">
                {t('explorePlatform')}
              </Button>
            </Link>
          </div>
          <p className="mt-4 text-xs text-[var(--cb-text-subtle)]">{t('demoModeDescription')}</p>
        </div>
      </section>

      <section className="bg-[var(--cb-surface)] py-12">
        <div className="mx-auto max-w-[var(--cb-container-xl)] px-4 sm:px-6">
          <h2 className="text-center text-2xl font-bold text-[var(--cb-text)]">
            {t('public.featuresTitle')}
          </h2>
          <p className="mt-2 text-center text-sm text-[var(--cb-text-muted)]">
            {t('public.featuresIntro')}
          </p>
          <div className="mt-8 grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
            {featureItems.map((f) => (
              <Card key={f.key}>
                <f.icon className="h-6 w-6 text-[var(--cb-secondary)]" aria-hidden="true" />
                <h3 className="mt-4 text-base font-semibold text-[var(--cb-text)]">
                  {t(`public.${f.key}`)}
                </h3>
                <p className="mt-2 text-sm leading-relaxed text-[var(--cb-text-muted)]">
                  {t(`public.${f.descKey}`)}
                </p>
              </Card>
            ))}
          </div>
        </div>
      </section>

      <section className="py-12">
        <div className="mx-auto max-w-[var(--cb-container-xl)] px-4 sm:px-6">
          <h2 className="text-center text-2xl font-bold text-[var(--cb-text)]">
            {t('public.howItWorksTitle')}
          </h2>
          <ol className="mt-8 grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
            {steps.map((s, idx) => (
              <li
                key={s}
                className="rounded-[var(--cb-radius-lg)] border border-[var(--cb-border)] bg-[var(--cb-surface)] p-4 text-center shadow-[var(--cb-shadow-sm)]"
              >
                <span className="flex h-8 w-8 mx-auto items-center justify-center rounded-full bg-[var(--cb-primary-light)] text-[var(--cb-primary)] font-bold text-sm">
                  {idx + 1}
                </span>
                <p className="mt-3 text-sm text-[var(--cb-text)]">{t(`public.${s}`)}</p>
              </li>
            ))}
          </ol>
          <p className="mt-6 text-center text-sm font-medium text-[var(--cb-warning)]">
            {t('public.aiDisclaimer')}
          </p>
        </div>
      </section>

      <section className="bg-[var(--cb-primary)] py-12 text-white">
        <div className="mx-auto max-w-[var(--cb-container-xl)] px-4 text-center sm:px-6">
          <h2 className="text-2xl font-bold">{t('tagline')}</h2>
          <div className="mt-6 flex flex-wrap justify-center gap-3">
            <Link to="/register">
              <Button variant="secondary" size="lg">
                {t('getStarted')}
              </Button>
            </Link>
            <Link to="/how-it-works">
              <Button variant="ghost" size="lg" className="text-white hover:bg-white/10">
                {t('learnMore')}
              </Button>
            </Link>
          </div>
        </div>
      </section>
    </div>
  )
}

export default HomePage
