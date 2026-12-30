import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, it, expect, vi, beforeEach } from 'vitest'

const { mockGet } = vi.hoisted(() => ({
  mockGet: vi.fn(),
}))

vi.mock('../services/apiClient', () => ({
  api: {
    get: mockGet,
    post: vi.fn(),
    patch: vi.fn(),
    put: vi.fn(),
    delete: vi.fn(),
  },
}))

import '../i18n'
import i18n from '../i18n'
import { AdminPopulationHealthPage } from '../pages/admin/AdminPopulationHealthPage'
import { TrendChart } from '../components/population/TrendChart'
import { DistributionList } from '../components/population/DistributionList'
import en from '../i18n/en.json'
import hi from '../i18n/hi.json'

const SUMMARY = {
  generated_at: '2026-12-29T10:00:00+00:00',
  not_clinical: true,
  disclaimer: 'Administrative only',
  patients: { total: 12, active: 10, inactive: 2, assigned: 8, unassigned: 4 },
  doctors: { verified: 3 },
  reports: { total: 9, pending_review: 2, reviewed: 7 },
  referrals: { total: 5, pending: 2, completed: 3 },
  appointments: { total: 6, pending: 2, completed: 4 },
  follow_ups: { total: 8, overdue: 1, completed: 6 },
  operational_priority: {
    assessed_patients: 12,
    unassessed_patients: 0,
    by_priority: { urgent: 1, high: 2, normal: 5, low: 4 },
  },
  engagement: {
    patients_with_reports: 7,
    patient_report_engagement_rate: 0.5833,
    report_review_completion_rate: 0.7778,
    referral_completion_rate: 0.6,
    appointment_completion_rate: 0.6667,
    follow_up_completion_rate: 0.75,
  },
}

const WORKFLOWS = {
  generated_at: '2026-12-29T10:00:00+00:00',
  reports: { total: 9, by_status: { pending: 2, reviewed: 7 } },
  referrals: {
    total: 5,
    by_status: {
      created: 1,
      pending: 1,
      accepted: 0,
      completed: 3,
      cancelled: 0,
      rejected: 0,
    },
  },
  appointments: { total: 6, by_status: { scheduled: 2, completed: 4, cancelled: 0 } },
  follow_ups: { total: 8, by_status: { pending: 1, completed: 6, overdue: 1 } },
  operational_workload: {
    pending_report_reviews: 2,
    overdue_follow_ups: 1,
    pending_referrals: 2,
    scheduled_appointments: 2,
    total_open: 7,
  },
}

const REFERRAL_APPOINTMENTS = {
  referrals: {
    total: 5,
    pending: 2,
    completed: 3,
    cancelled: 0,
    completion_rate: 0.6,
    by_status: WORKFLOWS.referrals.by_status,
  },
  appointments: {
    total: 6,
    pending: 2,
    completed: 4,
    cancelled: 0,
    completion_rate: 0.6667,
    by_status: WORKFLOWS.appointments.by_status,
  },
}

const PRIORITY = {
  total_patients: 12,
  assessed_patients: 12,
  unassessed_patients: 0,
  by_priority: { urgent: 1, high: 2, normal: 5, low: 4 },
}

const BREAKDOWNS = {
  available: false,
  dimensions: [],
  groups: [],
  suppressed_group_count: 0,
  minimum_group_size: 5,
  reason: 'Not available',
  known_limitations: ['No structured fields'],
}

const TRENDS = {
  range: {
    key: '30d',
    start: '2026-11-30T00:00:00+00:00',
    end: '2026-12-29T10:00:00+00:00',
    date_from: '2026-11-30',
    date_to: '2026-12-29',
    interval: 'day',
    buckets: [
      { key: '2026-12-28', label: '2026-12-28', start: '', end: '' },
      { key: '2026-12-29', label: '2026-12-29', start: '', end: '' },
    ],
  },
  series: {
    patient_registrations: [1, 2],
    report_uploads: [2, 1],
    reports_reviewed: [1, 1],
    referral_created: [0, 1],
    referral_completed: [0, 1],
    appointment_activity: [1, 0],
    followup_completed: [1, 0],
    operational_workload: [4, 3],
  },
  totals: {
    patient_registrations: 3,
    report_uploads: 3,
    reports_reviewed: 2,
    referral_created: 1,
    referral_completed: 1,
    appointment_activity: 1,
    followup_completed: 1,
    operational_workload: 7,
  },
}

function setupMocks(overrides: Record<string, unknown> = {}) {
  mockGet.mockImplementation((path: string) => {
    if (path.includes('/summary')) return Promise.resolve(overrides.summary ?? SUMMARY)
    if (path.includes('/trends')) return Promise.resolve(overrides.trends ?? TRENDS)
    if (path.includes('/workflows')) return Promise.resolve(overrides.workflows ?? WORKFLOWS)
    if (path.includes('/referrals-appointments'))
      return Promise.resolve(overrides.referralAppointments ?? REFERRAL_APPOINTMENTS)
    if (path.includes('/priority-distribution'))
      return Promise.resolve(overrides.priority ?? PRIORITY)
    if (path.includes('/breakdowns')) return Promise.resolve(overrides.breakdowns ?? BREAKDOWNS)
    return Promise.resolve({})
  })
}

function hasMatchingKeys(a: Record<string, unknown>, b: Record<string, unknown>): string[] {
  const missing: string[] = []
  for (const key of Object.keys(a)) {
    if (!(key in b)) {
      missing.push(key)
    } else if (
      typeof a[key] === 'object' &&
      a[key] !== null &&
      !Array.isArray(a[key]) &&
      typeof b[key] === 'object' &&
      b[key] !== null
    ) {
      missing.push(
        ...hasMatchingKeys(
          a[key] as Record<string, unknown>,
          b[key] as Record<string, unknown>,
        ).map((child) => `${key}.${child}`),
      )
    }
  }
  return missing
}

describe('Population health components', () => {
  beforeEach(async () => {
    await i18n.changeLanguage('en')
  })

  it('renders accessible trend chart description and screen-reader data table', () => {
    render(
      <TrendChart
        title="Test chart"
        description="Counts over time"
        buckets={TRENDS.range.buckets}
        series={[{ key: 'a', label: 'Series A', values: [1, 2], color: 'var(--cb-primary)' }]}
      />,
    )
    expect(
      screen.getByRole('img', { name: /Test chart chart. Counts over time/i }),
    ).toBeInTheDocument()
    expect(screen.getByRole('table')).toBeInTheDocument()
    expect(screen.getAllByText('2026-12-29').length).toBeGreaterThan(0)
    expect(screen.getAllByText('Series A').length).toBeGreaterThan(0)
  })

  it('shows empty chart message when all values are zero', () => {
    render(
      <TrendChart
        title="Empty chart"
        description="No activity"
        buckets={TRENDS.range.buckets}
        series={[{ key: 'a', label: 'Series A', values: [0, 0], color: 'var(--cb-primary)' }]}
      />,
    )
    expect(screen.getByText(/No activity in this date range/i)).toBeInTheDocument()
  })

  it('renders distribution list with labels and counts', () => {
    render(
      <DistributionList
        ariaLabel="Status distribution"
        items={[
          { key: 'a', label: 'Active', count: 4 },
          { key: 'b', label: 'Inactive', count: 2 },
        ]}
      />,
    )
    expect(screen.getByRole('list', { name: 'Status distribution' })).toBeInTheDocument()
    expect(screen.getByText('Active')).toBeInTheDocument()
    expect(screen.getByText('4')).toBeInTheDocument()
    expect(screen.getByText('Inactive')).toBeInTheDocument()
  })

  it('has matching English and Hindi population translation keys', () => {
    expect(hasMatchingKeys(en.population, hi.population)).toEqual([])
    expect(hasMatchingKeys(hi.population, en.population)).toEqual([])
    expect(en.populationHealth).toBeTruthy()
    expect(hi.populationHealth).toBeTruthy()
    expect(en.population.metrics.totalPatients).toBeTruthy()
    expect(hi.population.metrics.totalPatients).toBeTruthy()
  })
})

describe('AdminPopulationHealthPage', () => {
  beforeEach(async () => {
    vi.clearAllMocks()
    await i18n.changeLanguage('en')
    setupMocks()
  })

  it('shows loading state while analytics load', () => {
    mockGet.mockImplementation(() => new Promise(() => {}))
    render(<AdminPopulationHealthPage />)
    expect(screen.getByText(/loading/i)).toBeInTheDocument()
  })

  it('renders summary metrics, charts, workflow distribution and privacy notice', async () => {
    render(<AdminPopulationHealthPage />)
    await waitFor(() =>
      expect(screen.getAllByText('Total registered patients').length).toBeGreaterThan(0),
    )
    expect(screen.getAllByText('Verified doctors').length).toBeGreaterThan(0)
    expect(screen.getAllByText('Reports awaiting review').length).toBeGreaterThan(0)
    expect(screen.getByText('Patient report engagement rate')).toBeInTheDocument()
    expect(screen.getAllByText('58.3%').length).toBeGreaterThan(0)
    expect(
      screen.getByText(/Administrative and service-planning analytics only/i),
    ).toBeInTheDocument()
    expect(
      screen.getByRole('heading', { name: 'Patient registrations and referrals' }),
    ).toBeInTheDocument()
    expect(screen.getByRole('heading', { name: 'Workflow distribution' })).toBeInTheDocument()
    expect(screen.getByRole('heading', { name: 'Breakdowns not available' })).toBeInTheDocument()
    expect(screen.getByText(/Minimum group size for any future breakdown: 5/i)).toBeInTheDocument()
    expect(screen.getByText(/Showing 2026-11-30 to 2026-12-29/)).toBeInTheDocument()
  })

  it('shows all API requests use population health endpoints and no patient data is rendered', async () => {
    render(<AdminPopulationHealthPage />)
    await waitFor(() =>
      expect(screen.getAllByText('Total registered patients').length).toBeGreaterThan(0),
    )
    const paths = mockGet.mock.calls.map((call) => String(call[0]))
    expect(paths.some((p) => p.includes('/administration'))).toBe(false)
    expect(paths).toContain('/api/v1/admin/population-health/summary')
    expect(paths).toContain('/api/v1/admin/population-health/workflows')
    expect(paths).toContain('/api/v1/admin/population-health/referrals-appointments')
    expect(paths).toContain('/api/v1/admin/population-health/priority-distribution')
    expect(paths).toContain('/api/v1/admin/population-health/breakdowns')
    expect(paths.some((p) => p.includes('/api/v1/admin/population-health/trends?range=30d'))).toBe(
      true,
    )
    const bodyText = document.body.textContent ?? ''
    expect(bodyText).not.toContain('Synthetic Patient')
    expect(bodyText).not.toContain('@test.com')
  })

  it('changes date range and updates chart data', async () => {
    const user = userEvent.setup()
    render(<AdminPopulationHealthPage />)
    await waitFor(() =>
      expect(screen.getAllByText('Total registered patients').length).toBeGreaterThan(0),
    )
    const select = screen.getByLabelText('Date range')
    await user.selectOptions(select, '7d')
    await waitFor(() =>
      expect(mockGet).toHaveBeenCalledWith(
        expect.stringContaining('/api/v1/admin/population-health/trends?range=7d'),
      ),
    )
  })

  it('validates custom date range before requesting trends', async () => {
    const user = userEvent.setup()
    render(<AdminPopulationHealthPage />)
    await waitFor(() =>
      expect(screen.getAllByText('Total registered patients').length).toBeGreaterThan(0),
    )
    await user.selectOptions(screen.getByLabelText('Date range'), 'custom')
    await user.click(screen.getByRole('button', { name: 'Apply range' }))
    expect(screen.getByText('Select both start and end dates')).toBeInTheDocument()

    await user.type(screen.getByLabelText('From date'), '2026-12-10')
    await user.type(screen.getByLabelText('To date'), '2026-12-01')
    await user.click(screen.getByRole('button', { name: 'Apply range' }))
    expect(screen.getByText('Start date must be before or equal to end date')).toBeInTheDocument()
  })

  it('applies a valid custom date range', async () => {
    const user = userEvent.setup()
    render(<AdminPopulationHealthPage />)
    await waitFor(() =>
      expect(screen.getAllByText('Total registered patients').length).toBeGreaterThan(0),
    )
    await user.selectOptions(screen.getByLabelText('Date range'), 'custom')
    await user.type(screen.getByLabelText('From date'), '2026-12-01')
    await user.type(screen.getByLabelText('To date'), '2026-12-05')
    await user.click(screen.getByRole('button', { name: 'Apply range' }))
    await waitFor(() =>
      expect(mockGet).toHaveBeenCalledWith(
        expect.stringContaining(
          '/api/v1/admin/population-health/trends?range=custom&date_from=2026-12-01&date_to=2026-12-05',
        ),
      ),
    )
  })

  it('shows empty state for an empty database', async () => {
    const emptySummary = {
      ...SUMMARY,
      patients: { total: 0, active: 0, inactive: 0, assigned: 0, unassigned: 0 },
      doctors: { verified: 0 },
      reports: { total: 0, pending_review: 0, reviewed: 0 },
      referrals: { total: 0, pending: 0, completed: 0 },
      appointments: { total: 0, pending: 0, completed: 0 },
      follow_ups: { total: 0, overdue: 0, completed: 0 },
      operational_priority: {
        assessed_patients: 0,
        unassessed_patients: 0,
        by_priority: { urgent: 0, high: 0, normal: 0, low: 0 },
      },
      engagement: {
        ...SUMMARY.engagement,
        patients_with_reports: 0,
        patient_report_engagement_rate: null,
        report_review_completion_rate: null,
        referral_completion_rate: null,
        appointment_completion_rate: null,
        follow_up_completion_rate: null,
      },
    }
    setupMocks({ summary: emptySummary })
    render(<AdminPopulationHealthPage />)
    await waitFor(() =>
      expect(screen.getByText('No population health data yet')).toBeInTheDocument(),
    )
    expect(screen.getByText('No population health data yet')).toBeInTheDocument()
  })

  it('shows initial error and retries', async () => {
    let calls = 0
    mockGet.mockImplementation((path: string) => {
      if (path.includes('/summary')) {
        calls += 1
        if (calls === 1) return Promise.reject({ status: 500, message: 'boom' })
        return Promise.resolve(SUMMARY)
      }
      if (path.includes('/summary')) return Promise.resolve(SUMMARY)
      if (path.includes('/trends')) return Promise.resolve(TRENDS)
      if (path.includes('/workflows')) return Promise.resolve(WORKFLOWS)
      if (path.includes('/referrals-appointments')) return Promise.resolve(REFERRAL_APPOINTMENTS)
      if (path.includes('/priority-distribution')) return Promise.resolve(PRIORITY)
      if (path.includes('/breakdowns')) return Promise.resolve(BREAKDOWNS)
      return Promise.resolve({})
    })
    const user = userEvent.setup()
    render(<AdminPopulationHealthPage />)
    await waitFor(() =>
      expect(screen.getByText('Failed to load population health analytics')).toBeInTheDocument(),
    )
    await user.click(screen.getByRole('button', { name: 'Retry' }))
    await waitFor(() =>
      expect(screen.getAllByText('Total registered patients').length).toBeGreaterThan(0),
    )
  })

  it('shows trend error and retries trends only', async () => {
    let trendCalls = 0
    setupMocks()
    mockGet.mockImplementation((path: string) => {
      if (path.includes('/trends')) {
        trendCalls += 1
        if (trendCalls === 1) return Promise.reject({ status: 500 })
        return Promise.resolve(TRENDS)
      }
      if (path.includes('/summary')) return Promise.resolve(SUMMARY)
      if (path.includes('/workflows')) return Promise.resolve(WORKFLOWS)
      if (path.includes('/referrals-appointments')) return Promise.resolve(REFERRAL_APPOINTMENTS)
      if (path.includes('/priority-distribution')) return Promise.resolve(PRIORITY)
      if (path.includes('/breakdowns')) return Promise.resolve(BREAKDOWNS)
      return Promise.resolve({})
    })
    const user = userEvent.setup()
    render(<AdminPopulationHealthPage />)
    await waitFor(() =>
      expect(screen.getByText('Could not load trends for this range')).toBeInTheDocument(),
    )
    await user.click(screen.getByRole('button', { name: 'Retry' }))
    await waitFor(() =>
      expect(
        screen.getByRole('heading', { name: 'Patient registrations and referrals' }),
      ).toBeInTheDocument(),
    )
    expect(trendCalls).toBe(2)
  })

  it('renders Hindi labels with no visible English metric labels', async () => {
    await i18n.changeLanguage('hi')
    render(<AdminPopulationHealthPage />)
    await waitFor(() => expect(screen.getAllByText('कुल पंजीकृत मरीज़').length).toBeGreaterThan(0))
    expect(screen.getByText('जनसंख्या स्वास्थ्य बुद्धिमत्ता')).toBeInTheDocument()
    expect(screen.getAllByText('तिथि सीमा').length).toBeGreaterThan(0)
    expect(screen.getByText(/केवल प्रशासनिक और सेवा-योजना एनालिटिक्स/)).toBeInTheDocument()
    expect(screen.queryByText('Total registered patients')).not.toBeInTheDocument()
    expect(screen.getByRole('heading', { name: 'मरीज़ पंजीकरण और रेफ़रल' })).toBeInTheDocument()
    await i18n.changeLanguage('en')
  })
})
