import { useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { queryKnowledge } from '../services/api'

const STORAGE_KEY = 'prooflock-conversations-v1'

function readConversations() {
  try {
    return JSON.parse(localStorage.getItem(STORAGE_KEY) || '[]')
  } catch {
    return []
  }
}

function titleFrom(messages) {
  const first = messages.find((message) => message.role === 'user')
  return first?.content?.slice(0, 52) || 'New conversation'
}

export function useChat(initialId = null) {
  const [conversations, setConversations] = useState(readConversations)
  const [activeId, setActiveId] = useState(() => initialId || readConversations()[0]?.id || null)
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const controllerRef = useRef(null)
  const activeIdRef = useRef(activeId)

  const active = conversations.find((conversation) => conversation.id === activeId)
  const messages = active?.messages || []

  useEffect(() => {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(conversations))
  }, [conversations])

  const updateMessages = useCallback((updater) => {
    setConversations((current) => {
      const id = activeIdRef.current || crypto.randomUUID()
      activeIdRef.current = id
      const existing = current.find((conversation) => conversation.id === id)
      const nextMessages = typeof updater === 'function' ? updater(existing?.messages || []) : updater
      const conversation = {
        id,
        title: titleFrom(nextMessages),
        updatedAt: new Date().toISOString(),
        messages: nextMessages,
      }
      setActiveId(id)
      return [conversation, ...current.filter((item) => item.id !== id)]
    })
  }, [])

  const send = useCallback(async (question) => {
    const clean = question.trim()
    if (!clean || loading) return
    setError('')
    setLoading(true)
    const now = new Date().toISOString()
    updateMessages((current) => [...current, { id: crypto.randomUUID(), role: 'user', content: clean, createdAt: now }])
    controllerRef.current = new AbortController()
    try {
      const response = await queryKnowledge(clean, controllerRef.current.signal)
      updateMessages((current) => [
        ...current,
        {
          id: crypto.randomUUID(),
          role: 'assistant',
          content: response.answer,
          citations: response.citations,
          abstained: response.abstained,
          createdAt: new Date().toISOString(),
        },
      ])
    } catch (reason) {
      if (reason.name !== 'AbortError') setError(reason.message || 'The query failed.')
    } finally {
      setLoading(false)
      controllerRef.current = null
    }
  }, [loading, updateMessages])

  const stop = useCallback(() => controllerRef.current?.abort(), [])
  const clear = useCallback(() => {
    activeIdRef.current = null
    setActiveId(null)
    setError('')
  }, [])
  const loadConversation = useCallback((id) => {
    activeIdRef.current = id
    setActiveId(id)
    setError('')
  }, [])
  const deleteConversation = useCallback((id) => {
    setConversations((current) => current.filter((conversation) => conversation.id !== id))
    if (activeIdRef.current === id) {
      activeIdRef.current = null
      setActiveId(null)
    }
  }, [])

  const regenerate = useCallback(async () => {
    const lastQuestion = [...messages].reverse().find((message) => message.role === 'user')?.content
    if (!lastQuestion || loading) return
    updateMessages((current) => {
      const lastAssistant = current.map((message) => message.role).lastIndexOf('assistant')
      return lastAssistant >= 0 ? current.filter((_, index) => index !== lastAssistant) : current
    })
    await send(lastQuestion)
  }, [loading, messages, send, updateMessages])

  return useMemo(() => ({
    messages,
    conversations,
    activeId,
    loading,
    error,
    send,
    stop,
    clear,
    loadConversation,
    deleteConversation,
    regenerate,
  }), [messages, conversations, activeId, loading, error, send, stop, clear, loadConversation, deleteConversation, regenerate])
}
