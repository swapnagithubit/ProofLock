import { useEffect, useState } from 'react'
import { Activity, Database, Server, ShieldCheck } from 'lucide-react'
import { getHealth } from '../services/api'

export default function KnowledgePage() {
  const [health, setHealth] = useState(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    getHealth().then(setHealth).catch((reason) => setError(reason.message)).finally(() => setLoading(false))
  }, [])

  return (
    <div className="page">
      <div className="page-heading">
        <p className="eyebrow">Live backend information</p>
        <h1>Knowledge Base</h1>
        <p>Only values returned by the current API are shown.</p>
      </div>
      {error && <div className="error-banner">{error}</div>}
      {loading ? (
        <div className="skeleton-grid">{[1, 2, 3].map((item) => <div className="skeleton" key={item} />)}</div>
      ) : (
        <div className="health-grid">
          <div className="metric-card"><div className="metric-icon"><Activity size={19} /></div><p>API status</p><strong>{health?.status || 'Unavailable'}</strong></div>
          <div className="metric-card"><div className="metric-icon"><Server size={19} /></div><p>LLM provider</p><strong>{health?.llm_provider || 'Unavailable'}</strong></div>
          <div className="metric-card"><div className="metric-icon"><Database size={19} /></div><p>Embedding provider</p><strong>{health?.embedding_provider || 'Unavailable'}</strong></div>
          <div className="metric-card"><div className="metric-icon"><Database size={19} /></div><p>Vector database</p><strong>{health?.vector_database || 'Unavailable'}</strong></div>
        </div>
      )}
      <div className="info-card">
        <ShieldCheck size={22} />
        <div><h2>Persistent vector storage</h2><p>The backend uses Qdrant collection <code>{health?.qdrant_collection || 'prooflock_chunks'}</code> for vector search. Document and chunk counts are available from the document endpoint.</p></div>
      </div>
    </div>
  )
}
