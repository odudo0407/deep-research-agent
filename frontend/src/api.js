const BASE = ''

export async function startResearch(query, maxIterations, maxSubQuestions) {
  const resp = await fetch(`${BASE}/research`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ query, max_iterations: maxIterations, max_sub_questions: maxSubQuestions }),
  })
  if (!resp.ok) {
    const err = await resp.json().catch(() => ({}))
    throw new Error(err.detail || `HTTP ${resp.status}`)
  }
  return resp.json()
}

export async function getProgress(researchId) {
  const resp = await fetch(`${BASE}/research/${researchId}`)
  if (!resp.ok) throw new Error(`HTTP ${resp.status}`)
  return resp.json()
}

export async function getReport(researchId) {
  const resp = await fetch(`${BASE}/research/${researchId}/report`)
  if (!resp.ok) throw new Error(`HTTP ${resp.status}`)
  return resp.json()
}

export function streamProgress(researchId, onMessage, onError) {
  const es = new EventSource(`${BASE}/research/${researchId}/stream`)
  es.onmessage = (e) => {
    try { onMessage(JSON.parse(e.data)) } catch (_) {}
  }
  es.onerror = () => { es.close(); onError?.() }
  return es
}
