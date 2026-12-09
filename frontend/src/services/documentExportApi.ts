import { requestApiFile } from './api'
import type { ProjectDocumentExportPayload } from '../types'

export type DocumentExportFormat = 'pdf' | 'docx'

const mimeTypes: Record<DocumentExportFormat, string> = {
  pdf: 'application/pdf',
  docx: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
}

function downloadFilename(
  contentDisposition: string | null,
  format: DocumentExportFormat,
): string {
  const filename = contentDisposition?.match(/filename="?([^";]+)"?/i)?.[1]
  if (
    filename &&
    new RegExp(`^briefready-[a-z0-9][a-z0-9-]{0,63}\\.${format}$`, 'i').test(filename)
  ) {
    return filename
  }
  return `briefready-project-brief.${format}`
}

export async function exportProjectDocument(
  format: DocumentExportFormat,
  payload: ProjectDocumentExportPayload,
): Promise<void> {
  const file = await requestApiFile(
    `/exports/${format}`,
    {
      method: 'POST',
      headers: {
        Accept: mimeTypes[format],
        'Content-Type': 'application/json',
      },
      body: JSON.stringify(payload),
    },
    mimeTypes[format],
    `The server returned an invalid ${format.toUpperCase()} document.`,
  )

  const objectUrl = URL.createObjectURL(file.blob)
  try {
    const anchor = document.createElement('a')
    anchor.href = objectUrl
    anchor.download = downloadFilename(file.contentDisposition, format)
    anchor.hidden = true
    document.body.appendChild(anchor)
    try {
      anchor.click()
    } finally {
      anchor.remove()
    }
  } finally {
    window.setTimeout(() => URL.revokeObjectURL(objectUrl), 0)
  }
}
