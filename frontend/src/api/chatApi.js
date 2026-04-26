const BASE = '/api/v1'

export async function createSession() {
  const res = await fetch(`${BASE}/chat/session`, { method: 'POST' })
  if (!res.ok) throw new Error('Failed to create session')
  return res.json()
}

export class SessionNotFoundError extends Error {}

export async function sendMessage(sessionId, message, context = null) {
  const res = await fetch(`${BASE}/chat/message`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ session_id: sessionId, message, context }),
  })
  if (res.status === 404) throw new SessionNotFoundError()
  if (!res.ok) throw new Error('Failed to send message')
  return res.json()
}

export async function getHistory(sessionId) {
  const res = await fetch(`${BASE}/chat/history/${sessionId}`)
  if (res.status === 404) return null
  if (!res.ok) throw new Error('Failed to fetch history')
  return res.json()
}
