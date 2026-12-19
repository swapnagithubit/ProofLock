import { useEffect, useRef, useState } from 'react'
import { AlertTriangle, CheckCircle2, FileText, LoaderCircle, UploadCloud } from 'lucide-react'
import { getDocuments, uploadDocument } from '../services/api'

export default function DocumentsPage() {
  const [documents, setDocuments] = useState([])
  const [loading, setLoading] = useState(true)
  const [uploading, setUploading] = useState(false)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState('')
  const [dragging, setDragging] = useState(false)
  const inputRef = useRef(null)

  const refresh = async () => {
    setLoading(true)
    setError('')
    try {
      setDocuments(await getDocuments())
    } catch (reason) {
      setError(reason.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    refresh()
  }, [])

  const upload = async (file) => {
    if (!file || uploading) return
    const supported = ['.txt', '.md', '.pdf']
    if (!supported.includes(`.${file.name.split('.').pop().toLowerCase()}`)) {
      setError('Unsupported file type. Upload a TXT, MD, or PDF document.')
      return
    }
    setUploading(true)
    setError('')
    setNotice('')
    try {
      const result = await uploadDocument(file)
      setNotice(`${result.filename} was indexed with ${result.chunk_count} chunks.`)
      await refresh()
    } catch (reason) {
      setError(reason.message)
    } finally {
      setUploading(false)
      if (inputRef.current) inputRef.current.value = ''
    }
  }

  const onDrop = (event) => {
    event.preventDefault()
    setDragging(false)
    upload(event.dataTransfer.files?.[0])
  }

  return (
    <div className="page">
      <div className="page-heading">
        <p className="eyebrow">Document management</p>
        <h1>My Documents</h1>
        <p>Upload TXT, MD, or PDF documents. The backend extracts text, chunks it, generates embeddings, and updates the live index.</p>
      </div>
      <div
        className={`upload-zone ${dragging ? 'dragging' : ''}`}
        onDragOver={(event) => { event.preventDefault(); setDragging(true) }}
        onDragLeave={() => setDragging(false)}
        onDrop={onDrop}
      >
        <input
          ref={inputRef}
          type="file"
          accept=".txt,.md,.pdf"
          onChange={(event) => upload(event.target.files?.[0])}
          hidden
        />
        <div className="upload-icon">{uploading ? <LoaderCircle size={24} className="animate-spin" /> : <UploadCloud size={24} />}</div>
        <h2>{uploading ? 'Ingesting document…' : 'Drop a document here'}</h2>
        <p>{uploading ? 'The backend is extracting, chunking, and embedding the file.' : 'TXT, MD, and PDF files are supported.'}</p>
        <button className="primary-button" onClick={() => inputRef.current?.click()} disabled={uploading}>Browse files</button>
      </div>
      {error && <div className="error-banner"><AlertTriangle size={15} />{error}</div>}
      {notice && <div className="success-banner"><CheckCircle2 size={15} />{notice}</div>}

      <div className="document-section-heading">
        <h2>Indexed documents</h2>
        <span>{documents.length} document{documents.length === 1 ? '' : 's'}</span>
      </div>
      {loading ? (
        <div className="document-list"><div className="skeleton" /><div className="skeleton" /></div>
      ) : documents.length === 0 ? (
        <div className="empty-state"><FileText size={28} /><h2>No indexed documents</h2><p>Upload a document to add it to the knowledge base.</p></div>
      ) : (
        <div className="document-list">
          {documents.map((document) => (
            <article className="document-card" key={document.doc_id}>
              <div className="document-icon"><FileText size={20} /></div>
              <div className="document-details">
                <h3>{document.title}</h3>
                <p>{document.chunk_count} chunks · {new Date(document.updated_at).toLocaleString()}</p>
              </div>
              <span className={`status ${document.status}`}>{document.status}</span>
            </article>
          ))}
        </div>
      )}
    </div>
  )
}
