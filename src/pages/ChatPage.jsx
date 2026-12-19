import { useEffect, useRef, useState } from 'react'
import { useLocation } from 'react-router-dom'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import rehypeHighlight from 'rehype-highlight'
import { ArrowUp, Check, Copy, LoaderCircle, RotateCcw, Square, Trash2 } from 'lucide-react'
import SourcePanel from '../components/SourcePanel'
import { useChat } from '../hooks/useChat'

const suggestions = [
  'What should I verify before promoting a Redis replica?',
  'Explain the Redis failover guidance in the indexed sources.',
  'What evidence is available about sentinel quorum?',
]

function Message({ message }) {
  const [copied, setCopied] = useState(false)
  const copy = async () => {
    await navigator.clipboard.writeText(message.content)
    setCopied(true)
    setTimeout(() => setCopied(false), 1500)
  }

  return (
    <div className={`message-row ${message.role}`}>
      <div className={`avatar ${message.role}`}>{message.role === 'user' ? 'Y' : 'P'}</div>
      <div className="message-content">
        <div className="message-meta">
          <span>{message.role === 'user' ? 'You' : 'ProofLock'}</span>
          <time>{new Date(message.createdAt).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</time>
        </div>
        <div className="markdown">
          <ReactMarkdown remarkPlugins={[remarkGfm]} rehypePlugins={[rehypeHighlight]}>
            {message.content}
          </ReactMarkdown>
        </div>
        {message.role === 'assistant' && (
          <>
            <div className="message-actions">
              <button className="text-button" onClick={copy}>{copied ? <Check size={14} /> : <Copy size={14} />}{copied ? 'Copied' : 'Copy'}</button>
            </div>
            {message.abstained && <div className="abstain-note">The backend did not find sufficient grounded evidence.</div>}
            <SourcePanel citations={message.citations} />
          </>
        )}
      </div>
    </div>
  )
}

export default function ChatPage() {
  const location = useLocation()
  const params = new URLSearchParams(location.search)
  const chat = useChat(params.get('conversation'))
  const [input, setInput] = useState('')
  const endRef = useRef(null)
  const textareaRef = useRef(null)

  useEffect(() => {
    endRef.current?.scrollIntoView({ behavior: 'smooth', block: 'nearest' })
  }, [chat.messages, chat.loading])

  useEffect(() => {
    if (params.get('new') === 'true') chat.clear()
  }, [location.search])

  const submit = (value = input) => {
    if (!value.trim() || chat.loading) return
    chat.send(value)
    setInput('')
    textareaRef.current?.focus()
  }

  const onKeyDown = (event) => {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault()
      submit()
    }
  }

  return (
    <div className="chat-page">
      <div className="chat-toolbar">
        <div><p className="eyebrow">Grounded AI workspace</p><h1>AI Assistant</h1></div>
        {chat.messages.length > 0 && (
          <button className="secondary-button" onClick={chat.clear}><Trash2 size={15} />Clear conversation</button>
        )}
      </div>

      <div className="conversation">
        {chat.messages.length === 0 ? (
          <section className="welcome">
            <div className="welcome-mark"><span /></div>
            <p className="eyebrow">Knowledge, intelligently connected</p>
            <h2>Your knowledge,<br /><span>grounded and clear.</span></h2>
            <p>Ask questions about the evidence indexed by your ProofLock backend. Every answer is returned with the citations the API provides.</p>
            <div className="suggestion-grid">
              {suggestions.map((suggestion) => (
                <button key={suggestion} onClick={() => submit(suggestion)}>
                  <span>{suggestion}</span><ArrowUp size={15} />
                </button>
              ))}
            </div>
          </section>
        ) : (
          <div className="messages">
            {chat.messages.map((message) => <Message key={message.id} message={message} />)}
            {chat.loading && (
              <div className="message-row assistant">
                <div className="avatar assistant">P</div>
                <div className="thinking"><LoaderCircle size={16} className="animate-spin" />Searching indexed evidence and generating an answer…</div>
              </div>
            )}
            {chat.error && <div className="error-banner" role="alert">{chat.error}</div>}
            <div ref={endRef} />
          </div>
        )}
      </div>

      <div className="composer-wrap">
        <div className="composer">
          <textarea
            ref={textareaRef}
            value={input}
            onChange={(event) => setInput(event.target.value)}
            onKeyDown={onKeyDown}
            placeholder="Ask a question about your knowledge base…"
            rows={1}
            aria-label="Message"
          />
          <div className="composer-footer">
            <span>Enter to send · Shift + Enter for a new line</span>
            <div className="flex items-center gap-2">
              {chat.loading && <button className="stop-button" onClick={chat.stop}><Square size={13} />Stop</button>}
              {chat.messages.length > 0 && !chat.loading && (
                <button className="icon-button" onClick={chat.regenerate} aria-label="Regenerate response" title="Regenerate response"><RotateCcw size={17} /></button>
              )}
              <button className="send-button" onClick={() => submit()} disabled={!input.trim() || chat.loading} aria-label="Send message">
                <ArrowUp size={18} />
              </button>
            </div>
          </div>
        </div>
        <p className="composer-note">Answers are generated by the configured backend and grounded in returned citations.</p>
      </div>
    </div>
  )
}
