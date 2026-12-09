// @vitest-environment jsdom

import { cleanup, render, screen } from '@testing-library/react'
import { afterEach, describe, expect, it } from 'vitest'
import AppErrorBoundary from './AppErrorBoundary'

function ThrowDuringRender(): never {
  throw new Error('render failed')
}

afterEach(cleanup)

describe('AppErrorBoundary', () => {
  it('shows an accessible recovery message for render failures', () => {
    render(
      <AppErrorBoundary>
        <ThrowDuringRender />
      </AppErrorBoundary>,
    )

    expect(screen.getByRole('alert').textContent).toContain(
      'BriefReady could not display this page.',
    )
    expect(screen.queryByText('render failed')).toBeNull()
    expect(screen.getByRole('button', { name: 'Reload BriefReady' })).toBeTruthy()
  })
})
