import { useEffect, useRef, useState } from 'react'
import ReactMarkdown from 'react-markdown'
import './ChatPanel.css'

export default function ChatPanel({ messages, onSend, loading, pendingContext }) {
  const [input, setInput] = useState('')
  const bottomRef = useRef(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  function handleKeyDown(e) {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      submit()
    }
  }

  function submit() {
    const text = input.trim()
    if (!text || loading) return
    setInput('')
    onSend(text)
  }

  return (
    <div className="chat-panel">
      <div className="chat-panel__messages">
        {messages.length === 0 && (
          <p className="chat-panel__empty">Start a conversation with WidgetCo support.</p>
        )}
        {messages.map(msg => (
          <div key={msg.message_id} className={`chat-message chat-message--${msg.role}`}>
            <span className="chat-message__role">{msg.role === 'user' ? 'You' : 'Support'}</span>
            {msg.role === 'assistant'
              ? <ReactMarkdown>{msg.content}</ReactMarkdown>
              : <p>{msg.content}</p>
            }
          </div>
        ))}
        <div ref={bottomRef} />
      </div>
      <div className="chat-panel__input-area">
        {pendingContext && (
          <div className="chat-panel__context-hint">
            Context from content panel will be included
          </div>
        )}
        <div className="chat-panel__input-row">
          <textarea
            className="chat-panel__textarea"
            value={input}
            onChange={e => setInput(e.target.value)}
            onKeyDown={handleKeyDown}
            placeholder="Type a message…"
            rows={1}
            disabled={loading}
          />
          <button className="chat-panel__send" onClick={submit} disabled={loading || !input.trim()}>
            {loading ? '…' : 'Send'}
          </button>
        </div>
      </div>
    </div>
  )
}
