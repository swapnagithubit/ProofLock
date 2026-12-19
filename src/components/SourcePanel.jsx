import { ChevronDown, ExternalLink, FileText, Gauge } from 'lucide-react'
import { useState } from 'react'

export default function SourcePanel({ citations = [] }) {
  const [open, setOpen] = useState(false)
  if (!citations.length) return null

  return (
    <div className="source-panel">
      <button className="source-toggle" onClick={() => setOpen(!open)} aria-expanded={open}>
        <span className="flex items-center gap-2">
          <FileText size={15} />Sources & references
          <span className="count-badge">{citations.length}</span>
        </span>
        <ChevronDown size={16} className={open ? 'rotate-180' : ''} />
      </button>
      {open && (
        <div className="source-list">
          {citations.map((citation, index) => (
            <article className="source-card" key={`${citation.chunk_id}-${index}`}>
              <div className="flex items-start justify-between gap-3">
                <div>
                  <p className="source-title">{citation.title || 'Untitled source'}</p>
                  <p className="source-uri">{citation.source_uri || 'Source URI unavailable'}</p>
                </div>
                {citation.source_uri && (
                  <a href={citation.source_uri} target="_blank" rel="noreferrer" className="icon-button" aria-label="Open source">
                    <ExternalLink size={15} />
                  </a>
                )}
              </div>
              <div className="mt-3 flex flex-wrap gap-2 text-xs">
                <span className="meta-chip">Chunk {citation.chunk_id}</span>
                <span className="meta-chip">Doc {citation.doc_id}</span>
                {Number.isFinite(citation.rrf_score) && (
                  <span className="meta-chip"><Gauge size={12} /> RRF {citation.rrf_score.toFixed(4)}</span>
                )}
              </div>
            </article>
          ))}
        </div>
      )}
    </div>
  )
}
