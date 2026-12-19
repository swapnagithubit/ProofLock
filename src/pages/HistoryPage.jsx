import { useMemo, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Clock3, MessageSquare, Search, Trash2 } from 'lucide-react'
import { useChat } from '../hooks/useChat'

export default function HistoryPage() {
  const chat = useChat()
  const navigate = useNavigate()
  const [query, setQuery] = useState('')
  const filtered = useMemo(() => chat.conversations.filter((conversation) =>
    conversation.title.toLowerCase().includes(query.toLowerCase()),
  ), [chat.conversations, query])

  const open = (id) => {
    navigate(`/?conversation=${encodeURIComponent(id)}`)
  }

  return (
    <div className="page">
      <div className="page-heading">
        <p className="eyebrow">Local session history</p>
        <h1>Search History</h1>
        <p>Conversations are stored only in this browser. The backend does not provide persistent history.</p>
      </div>
      <div className="search-box"><Search size={17} /><input value={query} onChange={(event) => setQuery(event.target.value)} placeholder="Search conversations…" /></div>
      {filtered.length === 0 ? (
        <div className="empty-state"><Clock3 size={28} /><h2>No conversations found</h2><p>Questions asked in the assistant appear here for this browser session.</p></div>
      ) : (
        <div className="history-list">
          {filtered.map((conversation) => (
            <article className="history-card" key={conversation.id}>
              <button className="history-open" onClick={() => open(conversation.id)}>
                <MessageSquare size={18} />
                <div><h3>{conversation.title}</h3><p>{conversation.messages.length} messages · {new Date(conversation.updatedAt).toLocaleString()}</p></div>
              </button>
              <button className="icon-button" onClick={() => chat.deleteConversation(conversation.id)} aria-label="Delete conversation"><Trash2 size={16} /></button>
            </article>
          ))}
        </div>
      )}
    </div>
  )
}
