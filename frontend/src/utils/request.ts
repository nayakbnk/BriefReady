export const MAX_REQUEST_LENGTH = 10000
export const MIN_REQUEST_LENGTH = 20

export const SAMPLE_REQUEST =
  'Build a modern website for my business quickly. It should look professional and be easy to use.'

export function getCharacterCount(value: string): number {
  return Array.from(value).length
}

export function getRequestValidationMessage(value: string): string | null {
  const trimmedValue = value.trim()

  if (getCharacterCount(value) > MAX_REQUEST_LENGTH) {
    return `Keep the request under ${MAX_REQUEST_LENGTH.toLocaleString()} characters.`
  }

  if (!trimmedValue) {
    return 'Add the client’s project request before continuing.'
  }

  if (getCharacterCount(trimmedValue) < MIN_REQUEST_LENGTH) {
    return `Add a little more detail (at least ${MIN_REQUEST_LENGTH} characters).`
  }

  return null
}
