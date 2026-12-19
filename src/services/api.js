const configuredBase = import.meta.env.VITE_API_BASE_URL || '/api'
export const API_BASE_URL = configuredBase.replace(/\/$/, '')

async function request(path, options = {}) {
  let response
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      headers: { Accept: 'application/json', ...options.headers },
      ...options,
    })
  } catch (reason) {
    if (reason.name === 'AbortError') throw reason
    throw new Error('Cannot reach the ProofLock backend. Check that the API is running and the base URL is correct.')
  }

  let payload
  try {
    payload = await response.json()
  } catch {
    throw new Error(`Backend returned an invalid response (${response.status}).`)
  }

  if (!response.ok) {
    const detail = typeof payload.detail === 'string' ? payload.detail : payload.detail?.[0]?.msg
    throw new Error(detail || `Request failed (${response.status}).`)
  }
  return payload
}

export async function getHealth() {
  return request('/health')
}

export async function queryKnowledge(question, signal) {
  const payload = await request('/query', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      question,
      tenant_id: 'default',
      allowed_principals: [],
    }),
    signal,
  })

  if (typeof payload.answer !== 'string' || typeof payload.abstained !== 'boolean' || !Array.isArray(payload.citations)) {
    throw new Error('The backend returned an unexpected query response.')
  }
  return payload
}

export async function getDocuments() {
  const payload = await request('/documents')
  if (!Array.isArray(payload)) {
    throw new Error('The backend returned an unexpected document list.')
  }
  return payload
}

export async function uploadDocument(file, signal) {
  const form = new FormData()
  form.append('file', file)
  const payload = await request('/documents/upload', {
    method: 'POST',
    body: form,
    signal,
  })
  if (
    typeof payload.doc_id !== 'string'
    || typeof payload.chunk_count !== 'number'
    || payload.status !== 'indexed'
  ) {
    throw new Error('The backend returned an unexpected upload response.')
  }
  return payload
}
