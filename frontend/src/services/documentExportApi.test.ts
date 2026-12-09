// @vitest-environment jsdom

import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import type {
  ProjectAnalysis,
  ProjectBrief,
  ProjectDocumentExportPayload,
} from '../types'

const apiBaseUrl = 'http://127.0.0.1:5000/api'

const analysis: ProjectAnalysis = {
  projectOverview: 'A project overview.',
  confirmedRequirements: [],
  unclearRequirements: [],
  missingInformation: [],
  unverifiedRequirements: [],
  contradictions: [],
  constraints: [],
  deadlines: [],
  responsibilities: [],
  potentialDeliverables: [],
  clarificationQuestions: [],
}

const brief: ProjectBrief = {
  title: 'To be confirmed',
  overview: 'A project overview.',
  objectives: [],
  confirmedRequirements: [],
  functionalRequirements: [],
  potentialDeliverables: [],
  constraints: [],
  deadlines: [],
  milestones: [],
  responsibilities: [],
  acceptanceCriteria: [],
  unclearRequirements: [],
  missingInformation: [],
}

const payload: ProjectDocumentExportPayload = {
  projectDescription: 'A sufficiently long project description.',
  analysis,
  brief,
  deliverables: [],
  questions: [],
}

const mimeTypes = {
  pdf: 'application/pdf',
  docx: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
} as const

function mockResponse({
  status,
  mimeType,
  disposition,
  blob,
  errorPayload,
}: {
  status: number
  mimeType: string
  disposition?: string
  blob?: Blob
  errorPayload?: unknown
}) {
  const headers = new Map<string, string>([
    ['content-type', mimeType],
    ...(disposition ? [['content-disposition', disposition] as [string, string]] : []),
  ])
  return {
    ok: status >= 200 && status < 300,
    status,
    headers: {
      get: (name: string) => headers.get(name.toLowerCase()) ?? null,
    },
    blob: vi.fn().mockResolvedValue(blob ?? new Blob()),
    json: vi.fn().mockResolvedValue(errorPayload),
  }
}

beforeEach(() => {
  vi.stubEnv('VITE_API_BASE_URL', apiBaseUrl)
  vi.resetModules()
})

afterEach(() => {
  vi.useRealTimers()
  vi.restoreAllMocks()
  vi.unstubAllEnvs()
  vi.unstubAllGlobals()
  document.body.innerHTML = ''
})

describe('exportProjectDocument', () => {
  it.each(['pdf', 'docx'] as const)(
    'posts current project state and downloads the %s response',
    async (format) => {
      vi.useFakeTimers()
      const body = new Blob(['document contents'], { type: mimeTypes[format] })
      const fetchMock = vi.fn().mockResolvedValue(
        mockResponse({
          status: 200,
          mimeType: mimeTypes[format],
          disposition: `attachment; filename=briefready-project-brief.${format}`,
          blob: body,
        }),
      )
      const createObjectURL = vi.fn().mockReturnValue('blob:briefready-document')
      const revokeObjectURL = vi.fn()
      const clickedAnchors: HTMLAnchorElement[] = []
      vi.stubGlobal('fetch', fetchMock)
      vi.stubGlobal('URL', { createObjectURL, revokeObjectURL })
      vi.spyOn(HTMLAnchorElement.prototype, 'click').mockImplementation(function (
        this: HTMLAnchorElement,
      ) {
        clickedAnchors.push(this)
      })
      const { exportProjectDocument } = await import('./documentExportApi')

      await exportProjectDocument(format, payload)

      expect(fetchMock).toHaveBeenCalledWith(
        `${apiBaseUrl}/exports/${format}`,
        expect.objectContaining({
          method: 'POST',
          headers: {
            Accept: mimeTypes[format],
            'Content-Type': 'application/json',
          },
          body: JSON.stringify(payload),
        }),
      )
      expect(createObjectURL).toHaveBeenCalledWith(expect.any(Blob))
      expect(clickedAnchors).toHaveLength(1)
      expect(clickedAnchors[0]?.download).toBe(`briefready-project-brief.${format}`)
      expect(clickedAnchors[0]?.href).toBe('blob:briefready-document')
      expect(document.querySelector('a[download]')).toBeNull()
      expect(revokeObjectURL).not.toHaveBeenCalled()

      vi.runAllTimers()
      expect(revokeObjectURL).toHaveBeenCalledWith('blob:briefready-document')
    },
  )

  it('surfaces a backend JSON error without attempting a download', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(
        mockResponse({
          status: 400,
          mimeType: 'application/json',
          errorPayload: {
            success: false,
            message: 'Export data is invalid.',
            errors: [{ code: 'INVALID_EXPORT_REQUEST', message: 'Export data is invalid.' }],
          },
        }),
      ),
    )
    const { exportProjectDocument } = await import('./documentExportApi')

    await expect(exportProjectDocument('pdf', payload)).rejects.toMatchObject({
      name: 'ApiRequestError',
      message: 'Export data is invalid.',
      status: 400,
    })
  })

  it('rejects a successful response with the wrong MIME type', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockResolvedValue(
        mockResponse({
          status: 200,
          mimeType: 'text/html',
        }),
      ),
    )
    const { exportProjectDocument } = await import('./documentExportApi')

    await expect(exportProjectDocument('pdf', payload)).rejects.toMatchObject({
      name: 'ApiRequestError',
      message: 'The server returned an invalid PDF document.',
    })
  })
})
