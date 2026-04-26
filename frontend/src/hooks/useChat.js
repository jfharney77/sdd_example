import { useState, useEffect, useRef } from 'react'
import { createSession, sendMessage as apiSend, getHistory, SessionNotFoundError } from '../api/chatApi'

export default function useChat() {
  const [messages, setMessages] = useState([])
  const [loading, setLoading] = useState(false)
  const sessionId = useRef(null)

  useEffect(() => {
    async function init() {
      let id = sessionStorage.getItem('session_id')
      if (id) {
        const history = await getHistory(id)
        if (history) {
          sessionId.current = id
          setMessages(history.messages)
          return
        }
      }
      const session = await createSession()
      sessionStorage.setItem('session_id', session.session_id)
      sessionId.current = session.session_id
    }
    init()
  }, [])

  async function sendMessage(text, context = null) {
    const userMsg = { role: 'user', content: text, message_id: crypto.randomUUID(), created_at: new Date().toISOString() }
    setMessages(prev => [...prev, userMsg])
    setLoading(true)
    try {
      let response
      try {
        response = await apiSend(sessionId.current, text, context)
      } catch (err) {
        if (!(err instanceof SessionNotFoundError)) throw err
        const session = await createSession()
        sessionStorage.setItem('session_id', session.session_id)
        sessionId.current = session.session_id
        response = await apiSend(sessionId.current, text, context)
      }
      setMessages(prev => [...prev, response])
      return response.content_directive ?? null
    } catch {
      setMessages(prev => [...prev, {
        role: 'assistant',
        content: 'Something went wrong, please try again.',
        message_id: crypto.randomUUID(),
        created_at: new Date().toISOString(),
      }])
      return null
    } finally {
      setLoading(false)
    }
  }

  return { messages, sendMessage, loading }
}
