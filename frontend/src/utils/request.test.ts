import { describe, expect, it } from 'vitest'
import {
  MAX_REQUEST_LENGTH,
  MIN_REQUEST_LENGTH,
  SAMPLE_REQUEST,
  getCharacterCount,
  getRequestValidationMessage,
} from './request'

describe('project request validation', () => {
  it('rejects empty and whitespace-only input', () => {
    expect(getRequestValidationMessage('')).toContain('Add the client’s project request')
    expect(getRequestValidationMessage(' \t\n ')).toContain('Add the client’s project request')
  })

  it('measures the minimum after trimming', () => {
    expect(getRequestValidationMessage('x'.repeat(MIN_REQUEST_LENGTH - 1))).toContain(
      `${MIN_REQUEST_LENGTH} characters`,
    )
    expect(getRequestValidationMessage(`  ${'x'.repeat(MIN_REQUEST_LENGTH)}  `)).toBeNull()
  })

  it('accepts a request containing exactly 10,000 characters', () => {
    expect(getRequestValidationMessage('x'.repeat(MAX_REQUEST_LENGTH))).toBeNull()
  })

  it('rejects a request exceeding 10,000 characters', () => {
    expect(getRequestValidationMessage('x'.repeat(MAX_REQUEST_LENGTH + 1))).toContain(
      `${MAX_REQUEST_LENGTH.toLocaleString()} characters`,
    )
  })

  it('counts Unicode characters consistently with the backend', () => {
    expect(getCharacterCount('😀'.repeat(25))).toBe(25)
    expect(getRequestValidationMessage('😀'.repeat(MIN_REQUEST_LENGTH))).toBeNull()
  })

  it('uses the exact requested sample text', () => {
    expect(SAMPLE_REQUEST).toBe(
      'Build a modern website for my business quickly. It should look professional and be easy to use.',
    )
  })
})
