// @vitest-environment jsdom

import { cleanup, fireEvent, render, screen, within } from '@testing-library/react'
import { useState } from 'react'
import { afterEach, describe, expect, it } from 'vitest'
import { MemoryRouter } from 'react-router-dom'
import MobileNavigation from './MobileNavigation'

function NavigationHarness() {
  const [isOpen, setIsOpen] = useState(false)
  return (
    <MemoryRouter>
      <MobileNavigation
        isOpen={isOpen}
        onToggle={() => setIsOpen((open) => !open)}
        onClose={() => setIsOpen(false)}
      />
      <button type="button">Page action</button>
    </MemoryRouter>
  )
}

afterEach(cleanup)

describe('MobileNavigation', () => {
  it('traps keyboard focus in the open drawer and restores focus after Escape', () => {
    render(<NavigationHarness />)
    const toggle = screen.getByRole('button', { name: 'Open navigation menu' })
    fireEvent.click(toggle)

    const dialog = screen.getByRole('dialog', { name: 'Workspace navigation' })
    const closeButton = within(dialog).getByRole('button', {
      name: 'Close workspace navigation',
    })
    const links = within(dialog).getAllByRole('link')
    const lastLink = links[links.length - 1]
    if (!lastLink) {
      throw new Error('The mobile navigation drawer has no links.')
    }

    expect(document.activeElement).toBe(dialog)
    closeButton.focus()
    fireEvent.keyDown(closeButton, { key: 'Tab', shiftKey: true })
    expect(document.activeElement).toBe(lastLink)

    lastLink.focus()
    fireEvent.keyDown(lastLink, { key: 'Tab' })
    expect(document.activeElement).toBe(closeButton)

    fireEvent.keyDown(document, { key: 'Escape' })
    expect(screen.queryByRole('dialog', { name: 'Workspace navigation' })).toBeNull()
    expect(document.activeElement).toBe(toggle)
  })
})
