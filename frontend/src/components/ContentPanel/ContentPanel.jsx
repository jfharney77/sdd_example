import { useRef } from 'react'
import ReactMarkdown from 'react-markdown'
import DOMPurify from 'dompurify'
import './ContentPanel.css'

export default function ContentPanel({ directive, onContentEvent }) {
  const contentRef = useRef(null)

  function handleClick(e) {
    const target = e.target.closest('a, button')
    if (!target) return
    e.preventDefault()
    const context = target.textContent + (target.href ? ` (${target.href})` : '')
    onContentEvent(context)
  }

  return (
    <div className="content-panel">
      {!directive && (
        <div className="content-panel__placeholder">
          <p>Welcome to WidgetCo Support.</p>
          <p>How can we help you today?</p>
        </div>
      )}
      {directive && (
        <div className="content-panel__content" ref={contentRef} onClick={handleClick}>
          {directive.type === 'markdown' && (
            <ReactMarkdown>{directive.payload}</ReactMarkdown>
          )}
          {directive.type === 'html' && (
            <div dangerouslySetInnerHTML={{ __html: DOMPurify.sanitize(directive.payload) }} />
          )}
          {directive.type === 'message' && (
            <p className="content-panel__message">{directive.payload}</p>
          )}
          <button
            className="content-panel__inject-btn"
            onClick={(e) => { e.stopPropagation(); onContentEvent('User is viewing: ' + directive.payload.slice(0, 200)) }}
          >
            Send to chat
          </button>
        </div>
      )}
    </div>
  )
}
