const BASE = import.meta.env.VITE_API_BASE_URL || ''

async function parse(response) {
  const text = await response.text()
  try {
    return JSON.parse(text)
  } catch {
    return { error: text || `Request failed with status ${response.status}` }
  }
}

export async function analyzeImage(file, note, signal) {
  const body = new FormData()
  body.append('image', file)
  if (note) body.append('note', note)

  const response = await fetch(`${BASE}/api/analyze`, { method: 'POST', body, signal })
  const data = await parse(response)

  if (!response.ok) {
    throw new Error(data.error || `Analysis failed (${response.status}).`)
  }
  return data
}

export async function fetchHealth(signal) {
  const response = await fetch(`${BASE}/api/health`, { signal })
  if (!response.ok) throw new Error('Backend is not reachable.')
  return response.json()
}
