import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, it, expect, vi, beforeEach } from 'vitest'

const { mockGet, mockPost } = vi.hoisted(() => ({
  mockGet: vi.fn(),
  mockPost: vi.fn(),
}))

vi.mock('../services/apiClient', () => ({
  api: {
    get: mockGet,
    post: mockPost,
    patch: vi.fn(),
    put: vi.fn(),
    delete: vi.fn(),
  },
}))

import '../i18n'
import i18n from '../i18n'
import { AdminOperationalPrioritiesPage } from '../pages/admin/AdminOperationalPrioritiesPage'
import { DoctorPrioritiesPage } from '../pages/doctor/DoctorPrioritiesPage'
import { PriorityBadge } from '../components/priority/PriorityBadge'
import en from '../i18n/en.json'
import hi from '../i18n/hi.json'

const ITEM = {
  id: 'a1',
  assessment_id: 'a1',
  patient_id: 'p1',
  patient_name: 'Synthetic Patient',
  priority_level: 'high',
  priority_label: 'High operational attention',
  previous_priority_level: null,
  reasons: [
    {
      code: 'OPR-001',
      description: 'Medical report is awaiting doctor review and administrative follow-up.',
      priority_level: 'high',
      entity_type: 'report',
      entity_id: 'r1',
    },
  ],
  reason_codes: ['OPR-001'],
  source_facts: [{ entity_type: 'report', entity_id: 'r1' }],
  related_entities: [{ entity_type: 'report', entity_id: 'r1' }],
  rule_id: 'carebridge-operational-priority-SYSTEM',
  rule_version: '2026.12-v1',
  triggering_event: 'report_uploaded',
  assessed_at: '2026-12-28T10:00:00+00:00',
  assessment_status: 'active',
  is_override: false,
  is_overridden: false,
  override_reason: null,
  overridden_by: null,
  explanation: 'Priority: High operational attention',
  score: 50,
}

const SUMMARY = {
  by_priority: { urgent: 0, high: 1, normal: 0, low: 0 },
  total_current: 1,
  pending_report_reviews: 1,
  overdue_follow_ups: 0,
  pending_referrals: 0,
  coordination_backlog: 1,
}

const QUEUE = {
  items: [ITEM],
  total: 1,
  limit: 20,
  offset: 0,
  summary: SUMMARY,
}

const HISTORY = {
  items: [ITEM],
  total_history: 1,
  audit_events: [
    {
      id: 'e1',
      actor_role: null,
      action: 'operational_priority.assessed',
      target_id: 'a1',
      outcome: 'success',
      metadata: {},
      created_at: '2026-12-28T10:00:00+00:00',
    },
  ],
}

describe('PriorityBadge', () => {
  beforeEach(async () => {
    await i18n.changeLanguage('en')
  })

  it('shows text label and accessible aria-label, not color alone', () => {
    render(<PriorityBadge level="urgent" />)
    const badge = screen.getByLabelText(/Operational priority: Urgent operational attention/i)
    expect(badge).toBeInTheDocument()
    expect(badge).toHaveTextContent(/Urgent operational attention/i)
    expect(badge.textContent).toContain('!!')
  })

  it('translates labels in Hindi', async () => {
    await i18n.changeLanguage('hi')
    render(<PriorityBadge level="high" />)
    expect(screen.getByText(/उच्च कार्यात्मक ध्यान/)).toBeInTheDocument()
    await i18n.changeLanguage('en')
  })

  it('has matching English and Hindi priority translation keys', () => {
    const keys = Object.keys(en.priority) as (keyof typeof en.priority)[]
    for (const key of keys) {
      expect(hi.priority).toHaveProperty(key)
    }
    expect(en.priority.levels.urgent).toBeTruthy()
    expect(hi.priority.levels.urgent).toBeTruthy()
  })
})

describe('AdminOperationalPrioritiesPage', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    mockGet.mockImplementation((path: string) => {
      if (path.includes('/history')) return Promise.resolve(HISTORY)
      return Promise.resolve(QUEUE)
    })
    mockPost.mockResolvedValue({ ...ITEM, priority_level: 'normal', is_override: true })
  })

  it('shows loading state', () => {
    mockGet.mockImplementationOnce(() => new Promise(() => {}))
    render(<AdminOperationalPrioritiesPage />)
    expect(screen.getByText(/loading/i)).toBeInTheDocument()
  })

  it('renders priority overview, reasons and operational-not-clinical note', async () => {
    render(<AdminOperationalPrioritiesPage />)
    await waitFor(() => expect(screen.getByText('Synthetic Patient')).toBeInTheDocument())
    expect(screen.getByText(/not a clinical risk score/i)).toBeInTheDocument()
    expect(screen.getAllByText(/Medical report is awaiting doctor review/i).length).toBeGreaterThan(
      0,
    )
    expect(screen.getByText('Pending report reviews')).toBeInTheDocument()
  })

  it('shows error state and retries', async () => {
    let calls = 0
    mockGet.mockImplementation(() => {
      calls += 1
      if (calls === 1) return Promise.reject({ status: 500, message: 'boom' })
      return Promise.resolve(QUEUE)
    })
    const user = userEvent.setup()
    render(<AdminOperationalPrioritiesPage />)
    await waitFor(() =>
      expect(screen.getByText(/Failed to load operational priorities/i)).toBeInTheDocument(),
    )
    await user.click(screen.getByRole('button', { name: /retry/i }))
    await waitFor(() => expect(screen.getByText('Synthetic Patient')).toBeInTheDocument())
  })

  it('sends priority filter to the API', async () => {
    const user = userEvent.setup()
    render(<AdminOperationalPrioritiesPage />)
    await waitFor(() => expect(screen.getByText('Synthetic Patient')).toBeInTheDocument())
    const select = screen.getByLabelText('Priority level')
    await user.selectOptions(select, 'urgent')
    await waitFor(() =>
      expect(mockGet).toHaveBeenCalledWith(expect.stringContaining('priority_level=urgent')),
    )
  })

  it('loads history and shows audit trail on detail selection', async () => {
    const user = userEvent.setup()
    render(<AdminOperationalPrioritiesPage />)
    await waitFor(() => expect(screen.getByText('Synthetic Patient')).toBeInTheDocument())
    await user.click(screen.getByRole('button', { name: /view details/i }))
    await waitFor(() =>
      expect(mockGet).toHaveBeenCalledWith(
        expect.stringContaining('/api/v1/admin/operational-priorities/a1/history'),
      ),
    )
    await waitFor(() =>
      expect(screen.getByText('operational_priority.assessed')).toBeInTheDocument(),
    )
  })

  it('validates that an override reason is mandatory', async () => {
    const user = userEvent.setup()
    render(<AdminOperationalPrioritiesPage />)
    await waitFor(() => expect(screen.getByText('Synthetic Patient')).toBeInTheDocument())
    await user.click(screen.getByRole('button', { name: /view details/i }))
    await waitFor(() => expect(screen.getByText('Assessment detail')).toBeInTheDocument())
    await user.click(screen.getByRole('button', { name: /save override/i }))
    expect(screen.getByText(/override reason is required/i)).toBeInTheDocument()
    expect(mockPost).not.toHaveBeenCalled()
  })

  it('submits a valid override with explanation', async () => {
    const user = userEvent.setup()
    render(<AdminOperationalPrioritiesPage />)
    await waitFor(() => expect(screen.getByText('Synthetic Patient')).toBeInTheDocument())
    await user.click(screen.getByRole('button', { name: /view details/i }))
    await waitFor(() => expect(screen.getByText('Assessment detail')).toBeInTheDocument())
    const reasonBox = screen.getByLabelText('Override reason')
    await user.type(reasonBox, 'Scheduling adjustment by operations')
    await user.click(screen.getByRole('button', { name: /save override/i }))
    await waitFor(() =>
      expect(mockPost).toHaveBeenCalledWith('/api/v1/admin/operational-priorities/a1/override', {
        new_priority_level: 'high',
        reason: 'Scheduling adjustment by operations',
      }),
    )
  })

  it('recalculates priorities through the admin endpoint', async () => {
    const user = userEvent.setup()
    render(<AdminOperationalPrioritiesPage />)
    await waitFor(() => expect(screen.getByText('Synthetic Patient')).toBeInTheDocument())
    await user.click(screen.getByRole('button', { name: /recalculate priorities/i }))
    await waitFor(() =>
      expect(mockPost).toHaveBeenCalledWith('/api/v1/admin/operational-priorities/recalculate', {}),
    )
  })
})

describe('DoctorPrioritiesPage', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('loads the doctor-only endpoint and shows reasons without override controls', async () => {
    mockGet.mockResolvedValue(QUEUE)
    render(<DoctorPrioritiesPage />)
    await waitFor(() => expect(screen.getByText('Synthetic Patient')).toBeInTheDocument())
    expect(mockGet).toHaveBeenCalledWith(
      expect.stringContaining('/api/v1/doctors/me/operational-priorities'),
    )
    expect(screen.queryByRole('button', { name: /save override/i })).not.toBeInTheDocument()
    expect(screen.queryByRole('button', { name: /recalculate/i })).not.toBeInTheDocument()
  })

  it('shows empty state when no assessments exist', async () => {
    mockGet.mockResolvedValue({ ...QUEUE, items: [], total: 0 })
    render(<DoctorPrioritiesPage />)
    await waitFor(() =>
      expect(screen.getByText(/No operational priority assessments found/i)).toBeInTheDocument(),
    )
  })

  it('shows error state and retries', async () => {
    let calls = 0
    mockGet.mockImplementation(() => {
      calls += 1
      if (calls === 1) return Promise.reject({ status: 500 })
      return Promise.resolve(QUEUE)
    })
    const user = userEvent.setup()
    render(<DoctorPrioritiesPage />)
    await waitFor(() =>
      expect(screen.getByText(/Failed to load operational priorities/i)).toBeInTheDocument(),
    )
    await user.click(screen.getByRole('button', { name: /retry/i }))
    await waitFor(() => expect(screen.getByText('Synthetic Patient')).toBeInTheDocument())
  })
})
