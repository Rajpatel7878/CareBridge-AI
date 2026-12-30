import { useCallback, useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { api } from '../../services/apiClient'
import { PageContainer } from '../../components/layout/PageContainer'
import { PageHeader } from '../../components/layout/PageHeader'
import { Card } from '../../components/common/Card'
import { Badge } from '../../components/common/Badge'
import { Button } from '../../components/common/Button'
import { Select } from '../../components/forms/Select'
import { DataTable } from '../../components/data-display/DataTable'
import { StatCard } from '../../components/data-display/StatCard'
import { FilterBar } from '../../components/data-display/FilterBar'
import { ErrorState } from '../../components/feedback/ErrorState'
import { EmptyState } from '../../components/feedback/EmptyState'
import { PriorityBadge } from '../../components/priority/PriorityBadge'

interface PriorityReason {
  code: string
  description: string
  priority_level: string
  entity_type: string
  entity_id: string | null
}

interface PriorityItem {
  id: string
  patient_id: string
  patient_name?: string | null
  priority_level: string
  priority_label: string
  reasons: PriorityReason[]
  related_entities: { entity_type: string; entity_id: string }[]
  rule_id: string | null
  rule_version: string | null
  assessed_at: string
  assessment_status: string
  is_override: boolean
}

interface QueueResponse {
  items: PriorityItem[]
  total: number
  summary: {
    by_priority: Record<string, number>
    total_current: number
    pending_report_reviews: number
    overdue_follow_ups: number
    pending_referrals: number
    coordination_backlog: number
  }
}

export function DoctorPrioritiesPage() {
  const { t } = useTranslation()
  const [data, setData] = useState<QueueResponse | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [priorityFilter, setPriorityFilter] = useState('')

  const load = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const params = new URLSearchParams()
      if (priorityFilter) params.set('priority_level', priorityFilter)
      const result = await api.get<QueueResponse>(
        `/api/v1/doctors/me/operational-priorities?${params.toString()}`,
      )
      setData(result)
    } catch {
      setError(t('priority.loadError'))
    } finally {
      setLoading(false)
    }
  }, [priorityFilter, t])

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect
    void load()
  }, [load])

  const summary = data?.summary

  return (
    <PageContainer>
      <PageHeader title={t('priority.doctorTitle')} description={t('priority.subtitle')} />
      <p className="mb-4 text-xs font-medium text-[var(--cb-text-muted)]" role="note">
        {t('priority.notClinical')}
      </p>

      {summary ? (
        <div className="mb-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <StatCard
            title={t('priority.summary.urgent')}
            value={String(summary.by_priority.urgent ?? 0)}
          />
          <StatCard
            title={t('priority.summary.high')}
            value={String(summary.by_priority.high ?? 0)}
          />
          <StatCard
            title={t('priority.summary.normal')}
            value={String(summary.by_priority.normal ?? 0)}
          />
          <StatCard
            title={t('priority.summary.low')}
            value={String(summary.by_priority.low ?? 0)}
          />
        </div>
      ) : null}

      <Card className="mb-4">
        <FilterBar>
          <Select
            label={t('priority.filterPriority')}
            value={priorityFilter}
            onChange={(e) => setPriorityFilter(e.target.value)}
            options={[
              { value: '', label: t('priority.allLevels') },
              { value: 'urgent', label: t('priority.levels.urgent') },
              { value: 'high', label: t('priority.levels.high') },
              { value: 'normal', label: t('priority.levels.normal') },
              { value: 'low', label: t('priority.levels.low') },
            ]}
          />
        </FilterBar>
      </Card>

      {loading ? (
        <p className="text-sm text-[var(--cb-text-muted)]" role="status">
          {t('loading')}
        </p>
      ) : error ? (
        <ErrorState
          title={t('priority.loadError')}
          action={
            <Button size="sm" variant="secondary" onClick={() => void load()}>
              {t('priority.retry')}
            </Button>
          }
        />
      ) : !data || data.items.length === 0 ? (
        <EmptyState title={t('priority.empty')} description={t('priority.emptyDescription')} />
      ) : (
        <DataTable
          rows={data.items}
          getRowKey={(r) => r.id}
          columns={[
            {
              key: 'patient',
              header: t('priority.patient'),
              render: (r) => r.patient_name ?? r.patient_id,
            },
            {
              key: 'priority',
              header: t('priority.title'),
              render: (r) => <PriorityBadge level={r.priority_level} label={r.priority_label} />,
            },
            {
              key: 'reasons',
              header: t('priority.reasons'),
              render: (r) => (
                <ul className="list-disc pl-4 text-xs">
                  {r.reasons.map((reason, idx) => (
                    <li key={`${r.id}-${idx}`}>{reason.description}</li>
                  ))}
                </ul>
              ),
            },
            {
              key: 'tasks',
              header: t('priority.relatedTasks'),
              render: (r) => (
                <div className="flex flex-wrap gap-1">
                  {r.related_entities.length === 0 ? (
                    <span className="text-xs text-[var(--cb-text-muted)]">{t('na')}</span>
                  ) : (
                    r.related_entities.map((entity, idx) => (
                      <Badge key={`${r.id}-task-${idx}`} tone="neutral">
                        {t(`priority.entities.${entity.entity_type}`)}
                      </Badge>
                    ))
                  )}
                </div>
              ),
            },
            {
              key: 'status',
              header: t('priority.status'),
              render: (r) => (
                <Badge tone={r.is_override ? 'warning' : 'info'}>
                  {t(`priority.statuses.${r.assessment_status}`)}
                </Badge>
              ),
            },
            {
              key: 'assessed_at',
              header: t('priority.assessedAt'),
              render: (r) => new Date(r.assessed_at).toLocaleString(),
            },
          ]}
        />
      )}
      <p className="mt-4 text-xs text-[var(--cb-text-muted)]">{t('priority.disclaimer')}</p>
    </PageContainer>
  )
}

export default DoctorPrioritiesPage
