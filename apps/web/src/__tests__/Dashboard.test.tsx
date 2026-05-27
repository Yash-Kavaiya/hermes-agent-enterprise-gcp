import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import React from 'react'

// Mock the endpoints module
vi.mock('../api/endpoints', () => ({
  sessionsApi: {
    list: vi.fn().mockResolvedValue([
      { id: '1', title: 'Test Session', status: 'completed', risk_level: 'low', classification: 'internal', created_at: new Date().toISOString(), prompt: 'test', capabilities: [] },
    ]),
  },
  approvalsApi: {
    pending: vi.fn().mockResolvedValue([]),
  },
  sharesApi: {
    sharedWithMe: vi.fn().mockResolvedValue([]),
  },
}))

import Dashboard from '../pages/Dashboard'

function wrap(ui: React.ReactElement) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  return render(<QueryClientProvider client={qc}>{ui}</QueryClientProvider>)
}

describe('Dashboard', () => {
  it('renders heading', () => {
    wrap(<Dashboard />)
    expect(screen.getByText('Dashboard')).toBeInTheDocument()
  })

  it('renders stat labels', () => {
    wrap(<Dashboard />)
    expect(screen.getByText('My Sessions')).toBeInTheDocument()
    expect(screen.getByText('Pending Approvals')).toBeInTheDocument()
  })
})
