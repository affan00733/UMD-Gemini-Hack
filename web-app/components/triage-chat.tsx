"use client"

import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { useRef, useEffect, useState, FormEvent } from "react"

export function TriageChat() {
  const [messages, setMessages] = useState<Array<{ id: string; role: 'user'|'assistant'; content: string }>>([
    {
      id: "init-1",
      role: "assistant",
      content: "Hello! I'm Sanare, your medical triage assistant. I'm here to help you understand your symptoms and provide guidance on next steps. What brings you in today? Could you describe what you're experiencing?",
    },
  ])
  const [input, setInput] = useState("")
  const [isLoading, setIsLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [sessionId, setSessionId] = useState<string | null>(null)
  const [followup, setFollowup] = useState<string | null>(null)
  const [finished, setFinished] = useState(false)
  const [age, setAge] = useState<number | ''>('')
  const [sex, setSex] = useState<string>('')
  const [conditionsText, setConditionsText] = useState<string>('')
  const messagesEndRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" })
  }, [messages])

  useEffect(() => {
    // Initialize session on mount
    const init = async () => {
      try {
        const res = await fetch('/api/triage/session', { method: 'POST' })
        if (res.ok) {
          const data = await res.json()
          setSessionId(data.session_id)
        }
      } catch {}
    }
    init()
  }, [])

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault()
    const value = input.trim()
    if (!value || isLoading || !sessionId) return
    const userMsg = { id: crypto.randomUUID(), role: "user" as const, content: value }
    setMessages((m) => [...m, userMsg])
    setInput("")
    setIsLoading(true)
    setError(null)
    try {
      const res = await fetch('/api/triage/turn', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ session_id: sessionId, message: value, profile: buildProfile() }),
      })
      const data = await res.json()
      if (!res.ok) throw new Error(data?.error || 'Backend error')
      const assistantText = buildAssistantSummary(data)
      const assistantMsg = { id: crypto.randomUUID(), role: 'assistant' as const, content: assistantText }
      setMessages((m) => [...m, assistantMsg])
      const fq = data?.artifacts?.symptoms?.followup_questions
      const nextQ = Array.isArray(fq) && fq.length ? fq[0] : null
      setFollowup(nextQ)
      setFinished(!nextQ)
    } catch (e: any) {
      setError(e?.message || 'Request failed')
    } finally {
      setIsLoading(false)
    }
  }

  function buildAssistantSummary(payload: any) {
    const plan = payload?.artifacts?.plan || {}
    const symptoms = payload?.artifacts?.symptoms || {}
    const meta = payload?.artifacts?.meta || {}
    const lines: string[] = []
    const fq = symptoms?.followup_questions
    if (Array.isArray(fq) && fq.length) {
      // collecting: show only the single follow-up
      lines.push(`Follow-up: ${fq[0]}`)
    } else {
      // final summary: concise differential and citations (no urgency/do_now)
      const diff = Array.isArray(plan?.differential) ? plan.differential : []
      if (diff.length) {
        const top = diff.slice(0, 2)
        const label = top.map((d: any) => `${d?.condition ?? ''} (${d?.likelihood ?? ''})`).join('; ')
        lines.push(`Top considerations: ${label}`)
        const nexts: string[] = []
        for (const d of top) {
          const ns = d?.next_steps
          if (Array.isArray(ns) && ns.length && typeof ns[0] === 'string') {
            nexts.push(ns[0])
          } else if (typeof ns === 'string' && ns.trim()) {
            nexts.push(ns.trim())
          }
        }
        if (nexts.length) lines.push(`Suggested next steps: ${nexts.join('; ')}`)
      }
      const cites = Array.isArray(plan?.citations) ? plan.citations : []
      if (cites.length) {
        const citeStr = cites.slice(0, 3).map((c: any) => `${c?.label ?? ''}`).filter(Boolean).join(' • ')
        if (citeStr) lines.push(`Citations: ${citeStr}`)
      }
      if (!lines.length) lines.push('Thanks, noted.')
    }
    return lines.join('\n')
  }

  function buildProfile() {
    const conds = (conditionsText || '').split(',').map(s => s.trim()).filter(Boolean)
    const conditions = conds.map((name) => ({ name }))
    const demographics: any = {}
    if (age !== '' && !Number.isNaN(Number(age))) demographics.age = Number(age)
    if (sex) demographics.sex = sex
    return {
      demographics,
      conditions,
    }
  }

  return (
    <div className="flex flex-col h-screen bg-background">
      {/* Header */}
      <div className="border-b border-border bg-card/50 backdrop-blur-sm sticky top-0 z-50 p-4">
        <h2 className="text-2xl font-bold text-foreground">Health Assessment</h2>
        <p className="text-sm text-muted-foreground">Guided symptom triage with AI assistance</p>
      </div>

      {/* Messages Container */}
      <div className="flex-1 overflow-y-auto px-4 sm:px-6 lg:px-8 py-8 max-w-4xl mx-auto w-full">
        <div className="space-y-6">
          {messages.map((message) => (
            <div key={message.id} className={`flex ${message.role === "user" ? "justify-end" : "justify-start"}`}>
              <div
                className={`max-w-md rounded-lg px-4 py-3 ${
                  message.role === "user"
                    ? "bg-primary text-primary-foreground"
                    : "bg-card border border-border text-foreground"
                }`}
              >
                <p className="text-sm leading-relaxed whitespace-pre-wrap">{message.content}</p>
              </div>
            </div>
          ))}
          {isLoading && (
            <div className="flex justify-start">
              <div className="bg-card border border-border rounded-lg px-4 py-3">
                <div className="flex gap-2">
                  <div className="w-2 h-2 bg-accent rounded-full animate-bounce" />
                  <div className="w-2 h-2 bg-accent rounded-full animate-bounce" style={{ animationDelay: "0.2s" }} />
                  <div className="w-2 h-2 bg-accent rounded-full animate-bounce" style={{ animationDelay: "0.4s" }} />
                </div>
              </div>
            </div>
          )}
          {error && <div className="text-sm text-destructive">{error}</div>}
          <div ref={messagesEndRef} />
        </div>
      </div>

      {/* Input Area */}
      <div className="border-t border-border bg-card/50 backdrop-blur-sm sticky bottom-0 p-4">
        <div className="max-w-4xl mx-auto">
          {/* Profile bar */}
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 mb-3">
            <Input type="number" min={0} placeholder="Age" value={age} onChange={(e) => setAge(e.target.value === '' ? '' : Number(e.target.value))} />
            <Input placeholder="Sex (female/male/other)" value={sex} onChange={(e) => setSex(e.target.value)} />
            <Input placeholder="Conditions (comma separated)" value={conditionsText} onChange={(e) => setConditionsText(e.target.value)} />
          </div>
          {followup && (
            <div className="mb-2 text-sm text-muted-foreground">Assistant asks: <span className="text-foreground font-medium">{followup}</span></div>
          )}
          <form onSubmit={handleSubmit} className="flex gap-3">
            <Input
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder={followup ? 'Answer the follow-up...' : 'Describe your symptoms...'}
              disabled={isLoading || !sessionId}
              className="flex-1"
            />
            <Button
              type="submit"
              disabled={isLoading || !input.trim() || !sessionId}
              className="bg-primary hover:bg-primary/90 text-primary-foreground whitespace-nowrap"
            >
              {isLoading ? 'Sending...' : 'Send'}
            </Button>
            {finished && (
              <Button type="button" variant="ghost" onClick={() => { setFollowup(null); setFinished(false); }}>
                Finish
              </Button>
            )}
          </form>
          <p className="text-xs text-muted-foreground mt-2">
            This assessment is for informational purposes only and does not replace professional medical advice.
          </p>
        </div>
      </div>
    </div>
  )
}
