// @vitest-environment jsdom

import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { MemoryRouter } from 'react-router-dom'
import DashboardPage from './DashboardPage'

const mocks = vi.hoisted(() => ({
  checkBackendHealth: vi.fn(),
}))

vi.mock('../services/api', () => ({
  checkBackendHealth: mocks.checkBackendHealth,
}))

function renderDashboard() {
  return render(
    <MemoryRouter>
      <DashboardPage />
    </MemoryRouter>,
  )
}

beforeEach(() => {
  vi.resetAllMocks()
})

afterEach(cleanup)

describe('DashboardPage', () => {
  it('shows backend health while the check is pending and after it succeeds', async () => {
    let resolveHealth: (() => void) | undefined
    mocks.checkBackendHealth.mockImplementation(
      () =>
        new Promise<void>((resolve) => {
          resolveHealth = resolve
        }),
    )
    renderDashboard()

    expect(screen.getByText('Checking backend availability…')).toBeTruthy()
    resolveHealth?.()
    expect(await screen.findByText('Backend connected.')).toBeTruthy()
  })

  it('shows a useful failure and retries the backend health check', async () => {
    mocks.checkBackendHealth
      .mockRejectedValueOnce(new Error('Backend is unavailable.'))
      .mockResolvedValueOnce({ success: true })
    renderDashboard()

    expect(await screen.findByRole('alert')).toBeTruthy()
    expect(screen.getByText('Backend is unavailable.')).toBeTruthy()
    fireEvent.click(screen.getByRole('button', { name: 'Retry backend check' }))

    expect(await screen.findByText('Backend connected.')).toBeTruthy()
    expect(mocks.checkBackendHealth).toHaveBeenCalledTimes(2)
  })
})
