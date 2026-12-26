import { render, screen } from '@testing-library/react'
import { describe, it, expect } from 'vitest'
import { Button } from '../components/common/Button'
import { Badge } from '../components/common/Badge'
import { EmptyState } from '../components/feedback/EmptyState'
import { StatusBadge } from '../components/data-display/StatusBadge'

describe('Shared components', () => {
  it('renders Button', () => {
    render(<Button>Click me</Button>)
    expect(screen.getByRole('button', { name: /click me/i })).toBeInTheDocument()
  })

  it('renders Badge', () => {
    render(<Badge tone="success">Active</Badge>)
    expect(screen.getByText('Active')).toBeInTheDocument()
  })

  it('renders EmptyState', () => {
    render(<EmptyState title="Nothing here" description="Add data to begin." />)
    expect(screen.getByText('Nothing here')).toBeInTheDocument()
    expect(screen.getByText('Add data to begin.')).toBeInTheDocument()
  })

  it('renders StatusBadge', () => {
    render(<StatusBadge status="reviewed" />)
    expect(screen.getByText('reviewed')).toBeInTheDocument()
  })
})
