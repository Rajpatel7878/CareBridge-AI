import { useCallback, useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { api } from '../../services/apiClient'
import { PageContainer } from '../../components/layout/PageContainer'
import { PageHeader } from '../../components/layout/PageHeader'
import { Card } from '../../components/common/Card'
import { Button } from '../../components/common/Button'
import { Select } from '../../components/forms/Select'
import { TextInput } from '../../components/forms/TextInput'
import { StatCard } from '../../components/data-display/StatCard'
import { ErrorState } from '../../components/feedback/ErrorState'
import { EmptyState } from '../../components/feedback/EmptyState'
import { FilterBar } from '../../components/data-display/FilterBar'
import { DistributionList } from '../../components/population/DistributionList'
import { TrendChart, type TrendBucket } from '../../components/population/TrendChart'

interface PopulationSummary {
  generated_at: string
  not_clinical: boolean
  disclaimer: string
  patients: {
    total: number
    active: number
    inactive: number
    assigned: number
    unassigned: number
  }
  doctors: { verified: number }
  reports: { total: number; pending_review: number; reviewed: number }
  referrals: { total: number; pending: number; completed: number }
  appointments: { total: number; pending: number; completed: number }
  follow_ups: { total: number; overdue: number; completed: number }
  operational_priority: {
    assessed_patients: number
    unassessed_patients: number
    by_priority: Record<string, number>
  }
  engagement: {
    patients_with_reports: number
    patient_report_engagement_rate: number | null
    report_review_completion_rate: number | null
    referral_completion_rate: number | null
    appointment_completion_rate: number | null
    follow_up_completion_rate: number | null
  }
}

interface WorkflowDistribution {
  generated_at: string
  reports: { total: number; by_status: Record<string, number> }
  referrals: { total: number; by_status: Record<string, number> }
  appointments: { total: number; by_status: Record<string, number> }
  follow_ups: { total: number; by_status: Record<string, number> }
  operational_workload: {
    pending_report_reviews: number
    overdue_follow_ups: number
    pending_referrals: number
    scheduled_appointments: number
    total_open: number
  }
}

interface ReferralAppointmentAggregates {
  referrals: {
    total: number
    pending: number
    completed: number
    cancelled: number
    completion_rate: number | null
    by_status: Record<string, number>
  }
  appointments: {
    total: number
    pending: number
    completed: number
    cancelled: number
    completion_rate: number | null
    by_status: Record<string, number>
  }
}

interface PriorityDistribution {
  total_patients: number
  assessed_patients: number
  unassessed_patients: number
  by_priority: Record<string, number>
}

interface BreakdownResponse {
  available: boolean
  dimensions: string[]
  groups: unknown[]
  suppressed_group_count: number
  minimum_group_size: number
  reason: string
  known_limitations: string[]
}

interface TrendsResponse {
  range: {
    key: string
    start: string
    end: string
    date_from: string
    date_to: string
    interval: string
    buckets: TrendBucket[]
  }
  series: Record<string, number[]>
  totals: Record<string, number>
}

type TrendQuery =
  { range: '7d' | '30d' | '90d' | '12m' } | { range: 'custom'; date_from: string; date_to: string }

const SERIES_COLORS = [
  'var(--cb-primary)',
  'var(--cb-info)',
  'var(--cb-warning)',
  'var(--cb-error)',
  'var(--cb-success)',
]

function formatRate(value: number | null, fallback: string) {
  if (value === null || value === undefined) return fallback
  return `${(value * 100).toFixed(1)}%`
}

export function AdminPopulationHealthPage() {
  const { t } = useTranslation()
  const [summary, setSummary] = useState<PopulationSummary | null>(null)
  const [workflows, setWorkflows] = useState<WorkflowDistribution | null>(null)
  const [referralAppointments, setReferralAppointments] =
    useState<ReferralAppointmentAggregates | null>(null)
  const [priority, setPriority] = useState<PriorityDistribution | null>(null)
  const [breakdowns, setBreakdowns] = useState<BreakdownResponse | null>(null)
  const [trends, setTrends] = useState<TrendsResponse | null>(null)

  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [trendLoading, setTrendLoading] = useState(true)
  const [trendError, setTrendError] = useState<string | null>(null)

  const [rangeKey, setRangeKey] = useState('30d')
  const [customFrom, setCustomFrom] = useState('')
  const [customTo, setCustomTo] = useState('')
  const [customError, setCustomError] = useState<string | null>(null)
  const [trendQuery, setTrendQuery] = useState<TrendQuery>({ range: '30d' })

  const loadStatic = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const [s, w, r, p, b] = await Promise.all([
        api.get<PopulationSummary>('/api/v1/admin/population-health/summary'),
        api.get<WorkflowDistribution>('/api/v1/admin/population-health/workflows'),
        api.get<ReferralAppointmentAggregates>(
          '/api/v1/admin/population-health/referrals-appointments',
        ),
        api.get<PriorityDistribution>('/api/v1/admin/population-health/priority-distribution'),
        api.get<BreakdownResponse>('/api/v1/admin/population-health/breakdowns'),
      ])
      setSummary(s)
      setWorkflows(w)
      setReferralAppointments(r)
      setPriority(p)
      setBreakdowns(b)
    } catch {
      setError(t('population.loadError'))
    } finally {
      setLoading(false)
    }
  }, [t])

  const loadTrends = useCallback(async () => {
    setTrendLoading(true)
    setTrendError(null)
    try {
      const params = new URLSearchParams()
      params.set('range', trendQuery.range)
      if (trendQuery.range === 'custom') {
        params.set('date_from', trendQuery.date_from)
        params.set('date_to', trendQuery.date_to)
      }
      const result = await api.get<TrendsResponse>(
        `/api/v1/admin/population-health/trends?${params.toString()}`,
      )
      setTrends(result)
    } catch {
      setTrendError(t('population.rangeUnavailable'))
    } finally {
      setTrendLoading(false)
    }
  }, [t, trendQuery])

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect
    void loadStatic()
  }, [loadStatic])

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect
    void loadTrends()
  }, [loadTrends])

  function handleRangeChange(value: string) {
    setRangeKey(value)
    setCustomError(null)
    if (value !== 'custom') {
      setTrendQuery({ range: value as '7d' | '30d' | '90d' | '12m' })
      return
    }
    if (customFrom && customTo) {
      applyCustomRange(customFrom, customTo)
    }
  }

  function applyCustomRange(from: string, to: string) {
    if (!from || !to) {
      setCustomError(t('population.rangeRequired'))
      return
    }
    if (from > to) {
      setCustomError(t('population.rangeInvalid'))
      return
    }
    const today = new Date().toISOString().slice(0, 10)
    if (from > today || to > today) {
      setCustomError(t('population.rangeFuture'))
      return
    }
    const days = (Date.parse(`${to}T00:00:00Z`) - Date.parse(`${from}T00:00:00Z`)) / 86400000
    if (days > 366) {
      setCustomError(t('population.rangeTooLong'))
      return
    }
    setCustomError(null)
    setTrendQuery({ range: 'custom', date_from: from, date_to: to })
  }

  function retryAll() {
    void loadStatic()
    void loadTrends()
  }

  const rangeOptions = [
    { value: '7d', label: t('population.range7d') },
    { value: '30d', label: t('population.range30d') },
    { value: '90d', label: t('population.range90d') },
    { value: '12m', label: t('population.range12m') },
    { value: 'custom', label: t('population.rangeCustom') },
  ]

  const header = <PageHeader title={t('population.title')} description={t('population.subtitle')} />

  if (loading && !summary) {
    return (
      <PageContainer>
        {header}
        <p className="text-sm text-[var(--cb-text-muted)]" role="status">
          {t('loading')}
        </p>
      </PageContainer>
    )
  }

  if (error && !summary) {
    return (
      <PageContainer>
        {header}
        <ErrorState
          title={t('population.loadError')}
          action={
            <Button variant="secondary" onClick={retryAll}>
              {t('population.retry')}
            </Button>
          }
        />
      </PageContainer>
    )
  }

  if (!summary || !workflows || !referralAppointments || !priority || !breakdowns) {
    return (
      <PageContainer>
        {header}
        <ErrorState
          title={t('population.loadError')}
          action={
            <Button variant="secondary" onClick={retryAll}>
              {t('population.retry')}
            </Button>
          }
        />
      </PageContainer>
    )
  }

  const isEmpty =
    summary.patients.total === 0 &&
    summary.reports.total === 0 &&
    summary.referrals.total === 0 &&
    summary.appointments.total === 0 &&
    summary.follow_ups.total === 0 &&
    summary.operational_priority.assessed_patients === 0

  function workflowItems(
    byStatus: Record<string, number>,
  ): { key: string; label: string; count: number }[] {
    return Object.entries(byStatus).map(([key, count]) => ({
      key,
      label: t(`population.statuses.${key}`, { defaultValue: key }),
      count,
    }))
  }

  const buckets = trends?.range.buckets ?? []
  const series = (keys: string[]) =>
    keys.map((key, index) => ({
      key,
      label: t(`population.series.${key}`),
      values: trends?.series[key] ?? [],
      color: SERIES_COLORS[index % SERIES_COLORS.length],
    }))

  const trendCards = [
    {
      key: 'registrationsReferrals',
      title: t('population.charts.registrationsReferralsTitle'),
      description: t('population.charts.registrationsReferralsDesc'),
      keys: ['patient_registrations', 'referral_created', 'referral_completed'],
    },
    {
      key: 'reportsFollowUps',
      title: t('population.charts.reportsFollowUpsTitle'),
      description: t('population.charts.reportsFollowUpsDesc'),
      keys: ['report_uploads', 'reports_reviewed', 'followup_completed'],
    },
    {
      key: 'appointments',
      title: t('population.charts.appointmentsTitle'),
      description: t('population.charts.appointmentsDesc'),
      keys: ['appointment_activity'],
    },
    {
      key: 'workload',
      title: t('population.charts.workloadTitle'),
      description: t('population.charts.workloadDesc'),
      keys: ['operational_workload'],
    },
  ]

  const priorityItems = ['urgent', 'high', 'normal', 'low'].map((level) => ({
    key: level,
    label: t(`priority.levels.${level}`),
    count: priority.by_priority[level] ?? 0,
  }))

  const workloadItems = [
    {
      key: 'pending_report_reviews',
      label: t('population.workloadItems.pending_report_reviews'),
      count: workflows.operational_workload.pending_report_reviews,
    },
    {
      key: 'overdue_follow_ups',
      label: t('population.workloadItems.overdue_follow_ups'),
      count: workflows.operational_workload.overdue_follow_ups,
    },
    {
      key: 'pending_referrals',
      label: t('population.workloadItems.pending_referrals'),
      count: workflows.operational_workload.pending_referrals,
    },
    {
      key: 'scheduled_appointments',
      label: t('population.workloadItems.scheduled_appointments'),
      count: workflows.operational_workload.scheduled_appointments,
    },
  ]

  return (
    <PageContainer>
      {header}
      <p className="mb-4 text-xs font-medium text-[var(--cb-text-muted)]" role="note">
        {t('population.notClinical')}
      </p>

      <Card title={t('population.dateRange')} className="mb-6">
        <FilterBar>
          <Select
            label={t('population.dateRange')}
            value={rangeKey}
            onChange={(e) => handleRangeChange(e.target.value)}
            options={rangeOptions}
          />
          {rangeKey === 'custom' ? (
            <>
              <TextInput
                type="date"
                label={t('population.dateFrom')}
                value={customFrom}
                max={new Date().toISOString().slice(0, 10)}
                onChange={(e) => {
                  setCustomFrom(e.target.value)
                  setCustomError(null)
                }}
              />
              <TextInput
                type="date"
                label={t('population.dateTo')}
                value={customTo}
                max={new Date().toISOString().slice(0, 10)}
                onChange={(e) => {
                  setCustomTo(e.target.value)
                  setCustomError(null)
                }}
              />
              <Button variant="secondary" onClick={() => applyCustomRange(customFrom, customTo)}>
                {t('population.applyRange')}
              </Button>
            </>
          ) : null}
        </FilterBar>
        {customError ? (
          <p className="mt-2 text-sm text-[var(--cb-error)]" role="alert">
            {customError}
          </p>
        ) : null}
        {trends ? (
          <p className="mt-2 text-xs text-[var(--cb-text-muted)]" role="status">
            {t('population.rangeLabel', {
              start: trends.range.date_from,
              end: trends.range.date_to,
            })}{' '}
            ·{' '}
            {trends.range.interval === 'month'
              ? t('population.intervalMonth')
              : t('population.intervalDay')}
          </p>
        ) : null}
      </Card>

      {isEmpty ? (
        <EmptyState title={t('population.empty')} description={t('population.emptyDescription')} />
      ) : (
        <div className="flex min-w-0 flex-col gap-6">
          <section aria-label={t('population.sections.patients')}>
            <h2 className="mb-3 text-base font-semibold text-[var(--cb-text)]">
              {t('population.sections.patients')}
            </h2>
            <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
              <StatCard
                title={t('population.metrics.totalPatients')}
                value={String(summary.patients.total)}
              />
              <StatCard
                title={t('population.metrics.activePatients')}
                value={String(summary.patients.active)}
              />
              <StatCard
                title={t('population.metrics.inactivePatients')}
                value={String(summary.patients.inactive)}
              />
              <StatCard
                title={t('population.metrics.verifiedDoctors')}
                value={String(summary.doctors.verified)}
              />
              <StatCard
                title={t('population.metrics.assignedPatients')}
                value={String(summary.patients.assigned)}
              />
              <StatCard
                title={t('population.metrics.unassignedPatients')}
                value={String(summary.patients.unassigned)}
              />
            </div>
          </section>

          <section aria-label={t('population.sections.reports')}>
            <h2 className="mb-3 text-base font-semibold text-[var(--cb-text)]">
              {t('population.sections.reports')}
            </h2>
            <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
              <StatCard
                title={t('population.metrics.totalReports')}
                value={String(summary.reports.total)}
              />
              <StatCard
                title={t('population.metrics.pendingReports')}
                value={String(summary.reports.pending_review)}
              />
              <StatCard
                title={t('population.metrics.reviewedReports')}
                value={String(summary.reports.reviewed)}
              />
            </div>
          </section>

          <section aria-label={t('population.sections.referrals')}>
            <h2 className="mb-3 text-base font-semibold text-[var(--cb-text)]">
              {t('population.sections.referrals')}
            </h2>
            <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
              <StatCard
                title={t('population.metrics.totalReferrals')}
                value={String(summary.referrals.total)}
              />
              <StatCard
                title={t('population.metrics.pendingReferrals')}
                value={String(summary.referrals.pending)}
              />
              <StatCard
                title={t('population.metrics.completedReferrals')}
                value={String(summary.referrals.completed)}
              />
              <StatCard
                title={t('population.metrics.cancelledReferrals')}
                value={String(referralAppointments.referrals.cancelled)}
              />
            </div>
          </section>

          <section aria-label={t('population.sections.appointments')}>
            <h2 className="mb-3 text-base font-semibold text-[var(--cb-text)]">
              {t('population.sections.appointments')}
            </h2>
            <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
              <StatCard
                title={t('population.metrics.totalAppointments')}
                value={String(summary.appointments.total)}
              />
              <StatCard
                title={t('population.metrics.pendingAppointments')}
                value={String(summary.appointments.pending)}
              />
              <StatCard
                title={t('population.metrics.completedAppointments')}
                value={String(summary.appointments.completed)}
              />
              <StatCard
                title={t('population.metrics.cancelledAppointments')}
                value={String(referralAppointments.appointments.cancelled)}
              />
            </div>
          </section>

          <section aria-label={t('population.sections.followUps')}>
            <h2 className="mb-3 text-base font-semibold text-[var(--cb-text)]">
              {t('population.sections.followUps')}
            </h2>
            <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
              <StatCard
                title={t('population.metrics.totalFollowUps')}
                value={String(summary.follow_ups.total)}
              />
              <StatCard
                title={t('population.metrics.overdueFollowUps')}
                value={String(summary.follow_ups.overdue)}
              />
              <StatCard
                title={t('population.metrics.completedFollowUps')}
                value={String(summary.follow_ups.completed)}
              />
              <StatCard
                title={t('population.metrics.patientsWithReports')}
                value={String(summary.engagement.patients_with_reports)}
              />
            </div>
          </section>

          <section aria-label={t('population.sections.rates')}>
            <h2 className="mb-1 text-base font-semibold text-[var(--cb-text)]">
              {t('population.sections.rates')}
            </h2>
            <p className="mb-3 text-xs text-[var(--cb-text-muted)]">{t('population.rateNote')}</p>
            <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
              <StatCard
                title={t('population.metrics.patientEngagementRate')}
                value={formatRate(
                  summary.engagement.patient_report_engagement_rate,
                  t('notAvailable'),
                )}
                subtitle={t('population.rate')}
              />
              <StatCard
                title={t('population.metrics.reportReviewRate')}
                value={formatRate(
                  summary.engagement.report_review_completion_rate,
                  t('notAvailable'),
                )}
                subtitle={t('population.rate')}
              />
              <StatCard
                title={t('population.metrics.referralCompletionRate')}
                value={formatRate(summary.engagement.referral_completion_rate, t('notAvailable'))}
                subtitle={t('population.rate')}
              />
              <StatCard
                title={t('population.metrics.appointmentCompletionRate')}
                value={formatRate(
                  summary.engagement.appointment_completion_rate,
                  t('notAvailable'),
                )}
                subtitle={t('population.rate')}
              />
              <StatCard
                title={t('population.metrics.followUpCompletionRate')}
                value={formatRate(summary.engagement.follow_up_completion_rate, t('notAvailable'))}
                subtitle={t('population.rate')}
              />
            </div>
          </section>

          <section aria-label={t('population.sections.trends')} className="min-w-0">
            <h2 className="mb-3 text-base font-semibold text-[var(--cb-text)]">
              {t('population.sections.trends')}
            </h2>
            {trendLoading ? (
              <p className="text-sm text-[var(--cb-text-muted)]" role="status">
                {t('loading')}
              </p>
            ) : trendError ? (
              <ErrorState
                title={t('population.rangeUnavailable')}
                action={
                  <Button variant="secondary" size="sm" onClick={() => void loadTrends()}>
                    {t('population.retry')}
                  </Button>
                }
              />
            ) : trends ? (
              <div className="grid min-w-0 gap-6 lg:grid-cols-2">
                {trendCards.map((chart) => (
                  <Card key={chart.key} title={chart.title} className="min-w-0">
                    <TrendChart
                      title={chart.title}
                      description={chart.description}
                      buckets={buckets}
                      series={series(chart.keys)}
                    />
                  </Card>
                ))}
              </div>
            ) : null}
          </section>

          <section aria-label={t('population.sections.workflowDistribution')}>
            <h2 className="mb-3 text-base font-semibold text-[var(--cb-text)]">
              {t('population.sections.workflowDistribution')}
            </h2>
            <div className="grid min-w-0 gap-6 sm:grid-cols-2 xl:grid-cols-4">
              <Card title={t('population.workflow.reports')} className="min-w-0">
                <DistributionList
                  ariaLabel={t('population.workflow.reports')}
                  items={workflowItems(workflows.reports.by_status)}
                />
              </Card>
              <Card title={t('population.workflow.referrals')} className="min-w-0">
                <DistributionList
                  ariaLabel={t('population.workflow.referrals')}
                  items={workflowItems(workflows.referrals.by_status)}
                />
              </Card>
              <Card title={t('population.workflow.appointments')} className="min-w-0">
                <DistributionList
                  ariaLabel={t('population.workflow.appointments')}
                  items={workflowItems(workflows.appointments.by_status)}
                />
              </Card>
              <Card title={t('population.workflow.followUps')} className="min-w-0">
                <DistributionList
                  ariaLabel={t('population.workflow.followUps')}
                  items={workflowItems(workflows.follow_ups.by_status)}
                />
              </Card>
            </div>
          </section>

          <section aria-label={t('population.sections.referralAppointment')} className="min-w-0">
            <h2 className="mb-3 text-base font-semibold text-[var(--cb-text)]">
              {t('population.sections.referralAppointment')}
            </h2>
            <div className="grid min-w-0 gap-6 lg:grid-cols-2">
              <Card title={t('population.referralInsights.referrals')} className="min-w-0">
                <div className="grid gap-4 sm:grid-cols-2">
                  <StatCard
                    title={t('population.metrics.totalReferrals')}
                    value={String(referralAppointments.referrals.total)}
                  />
                  <StatCard
                    title={t('population.metrics.pendingReferrals')}
                    value={String(referralAppointments.referrals.pending)}
                  />
                  <StatCard
                    title={t('population.metrics.completedReferrals')}
                    value={String(referralAppointments.referrals.completed)}
                  />
                  <StatCard
                    title={t('population.referralInsights.completionRate')}
                    value={formatRate(
                      referralAppointments.referrals.completion_rate,
                      t('notAvailable'),
                    )}
                    subtitle={t('population.rate')}
                  />
                </div>
                <p className="mt-3 text-xs text-[var(--cb-text-muted)]">
                  {t('population.referralInsights.rateDefinition')}
                </p>
              </Card>
              <Card title={t('population.referralInsights.appointments')} className="min-w-0">
                <div className="grid gap-4 sm:grid-cols-2">
                  <StatCard
                    title={t('population.metrics.totalAppointments')}
                    value={String(referralAppointments.appointments.total)}
                  />
                  <StatCard
                    title={t('population.metrics.pendingAppointments')}
                    value={String(referralAppointments.appointments.pending)}
                  />
                  <StatCard
                    title={t('population.metrics.completedAppointments')}
                    value={String(referralAppointments.appointments.completed)}
                  />
                  <StatCard
                    title={t('population.referralInsights.completionRate')}
                    value={formatRate(
                      referralAppointments.appointments.completion_rate,
                      t('notAvailable'),
                    )}
                    subtitle={t('population.rate')}
                  />
                </div>
                <p className="mt-3 text-xs text-[var(--cb-text-muted)]">
                  {t('population.referralInsights.rateDefinition')}
                </p>
              </Card>
            </div>
          </section>

          <section aria-label={t('population.sections.priorityWorkload')}>
            <h2 className="mb-3 text-base font-semibold text-[var(--cb-text)]">
              {t('population.sections.priorityWorkload')}
            </h2>
            <div className="grid min-w-0 gap-6 lg:grid-cols-2">
              <Card title={t('population.workflow.workload')} className="min-w-0">
                <div className="mb-4 grid gap-4 sm:grid-cols-2">
                  <StatCard
                    title={t('population.metrics.totalOpenWorkload')}
                    value={String(workflows.operational_workload.total_open)}
                  />
                  <StatCard
                    title={t('population.metrics.assessedPatients')}
                    value={String(priority.assessed_patients)}
                  />
                </div>
                <DistributionList
                  ariaLabel={t('population.workflow.workload')}
                  items={workloadItems}
                />
              </Card>
              <Card title={t('population.sections.priorityWorkload')} className="min-w-0">
                <div className="mb-4 grid gap-4 sm:grid-cols-2">
                  <StatCard
                    title={t('population.priority.totalPatients')}
                    value={String(priority.total_patients)}
                  />
                  <StatCard
                    title={t('population.priority.unassessed')}
                    value={String(priority.unassessed_patients)}
                  />
                </div>
                <DistributionList
                  ariaLabel={t('population.sections.priorityWorkload')}
                  items={priorityItems}
                />
              </Card>
            </div>
          </section>

          <section aria-label={t('population.sections.breakdowns')}>
            <h2 className="mb-3 text-base font-semibold text-[var(--cb-text)]">
              {t('population.sections.breakdowns')}
            </h2>
            <Card className="min-w-0">
              {breakdowns.available ? null : (
                <div className="text-sm text-[var(--cb-text)]">
                  <h3 className="font-semibold">{t('population.breakdowns.unavailableTitle')}</h3>
                  <p className="mt-1 text-[var(--cb-text-muted)]">
                    {t('population.breakdowns.unavailableDescription')}
                  </p>
                  <p className="mt-2 text-xs text-[var(--cb-text-muted)]">
                    {t('population.breakdowns.minimumGroup', {
                      size: breakdowns.minimum_group_size,
                    })}
                  </p>
                  <h4 className="mt-4 text-xs font-semibold uppercase text-[var(--cb-text-muted)]">
                    {t('population.breakdowns.limitations')}
                  </h4>
                  <ul className="mt-1 list-disc pl-5 text-xs text-[var(--cb-text-muted)]">
                    <li>{t('population.breakdowns.limitation1')}</li>
                    <li>{t('population.breakdowns.limitation2')}</li>
                    <li>{t('population.breakdowns.limitation3')}</li>
                  </ul>
                </div>
              )}
            </Card>
          </section>
        </div>
      )}
    </PageContainer>
  )
}

export default AdminPopulationHealthPage
