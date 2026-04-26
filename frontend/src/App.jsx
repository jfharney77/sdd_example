import { useState } from 'react'
import ChatPanel from './components/ChatPanel/ChatPanel'
import ContentPanel from './components/ContentPanel/ContentPanel'
import useChat from './hooks/useChat'
import './App.css'

export default function App() {
  const { messages, sendMessage, loading } = useChat()
  const [contentDirective, setContentDirective] = useState(null)
  const [pendingContext, setPendingContext] = useState(null)

  async function handleSend(text) {
    const directive = await sendMessage(text, pendingContext)
    setPendingContext(null)
    if (directive) setContentDirective(directive)
  }

  function handleContentEvent(context) {
    setPendingContext(context)
  }

  return (
    <div className="app">
      <header className="app-header">
        <span className="app-header__logo">WidgetCo</span>
        <span className="app-header__subtitle">Support Center</span>
      </header>
      <main className="app-body">
        <ContentPanel directive={contentDirective} onContentEvent={handleContentEvent} />
        <ChatPanel messages={messages} onSend={handleSend} loading={loading} pendingContext={pendingContext} />
      </main>
    </div>
  )
}
