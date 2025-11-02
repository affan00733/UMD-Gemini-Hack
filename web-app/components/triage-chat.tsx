"use client"

import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { useRef, useEffect, useState } from "react"
import type { TriageResponse } from "@/lib/api"
import { triage as triageApi } from "@/lib/api"

type ChatMessage = { id: string; role: "user" | "assistant"; content: string }

export function TriageChat() {
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      id: "1",
      role: "assistant",
      content:
        "Hello! I'm Sanare, your medical triage assistant. I'm here to help you understand your symptoms and provide guidance on next steps. What brings you in today? Could you describe what you're experiencing?",
    },
  ])

  const [text, setText] = useState("")
  const [plan, setPlan] = useState<TriageResponse | null>(null)
  const [isLoading, setIsLoading] = useState(false)
  const [callingBackend, setCallingBackend] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const messagesEndRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" })
  }, [messages])

  async function runStructuredTriage() {
    const lastUser = [...messages].reverse().find((m) => m.role === "user")
    if (!lastUser) return
    try {
      setCallingBackend(true)
      setError(null)
      const resp = await triageApi(lastUser.content as string, "en")
      setPlan(resp)
    } catch (e: any) {
      setError(e?.message || "Failed to contact backend")
    } finally {
      setCallingBackend(false)
    }
  }

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault()
    const value = text.trim()
    if (!value) return
    setIsLoading(true)
    const newMsg: ChatMessage = { id: String(Date.now()), role: "user", content: value }
    setMessages((prev) => [...prev, newMsg])
    setText("")
    // For now, no LLM chat; structured plan button triggers backend
    setIsLoading(false)
  }

  return (
    <div className="flex flex-col h-screen bg-background">
      {/* Header */}
      <div className="border-b border-border bg-card/50 backdrop-blur-sm sticky top-0 z-50 p-4">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-2xl font-bold text-foreground">Health Assessment</h2>
            <p className="text-sm text-muted-foreground">Guided symptom triage with AI assistance</p>
          </div>
          <div className="flex gap-2">
            <Button variant="outline" onClick={runStructuredTriage} disabled={callingBackend}>
              {callingBackend ? "Analyzing…" : "Get Structured Plan"}
            </Button>
          </div>
        </div>
      </div>

      <div className="grid md:grid-cols-2 gap-0 md:gap-6 flex-1 overflow-hidden">
        {/* Messages Container */}
        <div className="flex flex-col overflow-y-auto px-4 sm:px-6 lg:px-8 py-6">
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
            {(isLoading || callingBackend) && (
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
            <div ref={messagesEndRef} />
          </div>
        </div>

        {/* Plan Panel */}
        <div className="border-t md:border-t-0 md:border-l border-border overflow-y-auto px-4 sm:px-6 lg:px-8 py-6">
          {!plan ? (
            <div className="text-sm text-muted-foreground">
              After you describe your symptoms, click "Get Structured Plan" to generate an evidence-grounded summary.
            </div>
          ) : (
            <div className="space-y-6">
              {/* Urgency */}
              <div className="bg-card border border-border rounded-lg p-4">
                <div className="text-xs uppercase text-muted-foreground">Urgency</div>
                <div className="text-xl font-semibold mt-1">{plan.urgency}</div>
                {plan.do_now?.length > 0 && (
                  <ul className="list-disc pl-5 mt-2 text-sm">
                    {plan.do_now.map((d, i) => (
                      <li key={i}>{d}</li>
                    ))}
                  </ul>
                )}
              </div>

              {/* Differential */}
              {plan.differential?.length > 0 && (
                <div className="bg-card border border-border rounded-lg p-4">
                  <div className="text-sm font-semibold mb-2">Possible causes</div>
                  <div className="space-y-3">
                    {plan.differential.map((d, i) => (
                      <div key={i} className="border border-border rounded-md p-3">
                        <div className="flex items-center justify-between">
                          <div className="font-medium">{d.condition}</div>
                          <div className="text-xs text-muted-foreground">{d.likelihood}</div>
                        </div>
                        {d.rationale?.length > 0 && (
                          <div className="text-xs text-muted-foreground mt-1">Why: {d.rationale.join(", ")}</div>
                        )}
                        {d.next_steps?.length ? (
                          <ul className="list-disc pl-5 mt-2 text-sm">
                            {d.next_steps.map((s, j) => (
                              <li key={j}>{s}</li>
                            ))}
                          </ul>
                        ) : null}
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Tracking & Questions */}
              {(plan.what_to_track?.length || plan.questions_for_doctor?.length) && (
                <div className="grid md:grid-cols-2 gap-4">
                  {plan.what_to_track?.length ? (
                    <div className="bg-card border border-border rounded-lg p-4">
                      <div className="text-sm font-semibold mb-2">What to track</div>
                      <ul className="list-disc pl-5 text-sm space-y-1">
                        {plan.what_to_track.map((t, i) => (
                          <li key={i}>{t}</li>
                        ))}
                      </ul>
                    </div>
                  ) : null}
                  {plan.questions_for_doctor?.length ? (
                    <div className="bg-card border border-border rounded-lg p-4">
                      <div className="text-sm font-semibold mb-2">Questions for your clinician</div>
                      <ul className="list-disc pl-5 text-sm space-y-1">
                        {plan.questions_for_doctor.map((t, i) => (
                          <li key={i}>{t}</li>
                        ))}
                      </ul>
                    </div>
                  ) : null}
                </div>
              )}

              {/* Citations */}
              {plan.citations?.length ? (
                <div className="bg-card border border-border rounded-lg p-4">
                  <div className="text-sm font-semibold mb-2">Citations</div>
                  <ul className="list-disc pl-5 text-sm space-y-1">
                    {plan.citations.map((c, i) => (
                      <li key={i}>
                        <a className="underline" href={c.url} target="_blank" rel="noreferrer">
                          {c.label}
                        </a>
                      </li>
                    ))}
                  </ul>
                </div>
              ) : null}

              {/* Disclaimer */}
              <div className="bg-muted/50 rounded-lg p-3 text-xs text-muted-foreground">
                {plan.disclaimer || "This is not medical advice."}
              </div>
            </div>
          )}

          {error && <div className="mt-4 text-sm text-destructive">{error}</div>}
        </div>
      </div>

      {/* Input Area */}
      <div className="border-t border-border bg-card/50 backdrop-blur-sm sticky bottom-0 p-4">
        <div className="max-w-4xl mx-auto">
          <form onSubmit={onSubmit} className="flex gap-3">
            <Input
              value={text}
              onChange={(e) => setText(e.target.value)}
              placeholder="Describe your symptoms or answer the question..."
              disabled={isLoading}
              className="flex-1"
            />
            <Button
              type="submit"
              disabled={isLoading || !text.trim()}
              className="bg-primary hover:bg-primary/90 text-primary-foreground whitespace-nowrap"
            >
              {isLoading ? "Analyzing..." : "Send"}
            </Button>
          </form>
          <p className="text-xs text-muted-foreground mt-2">
            This assessment is for informational purposes only and does not replace professional medical advice.
          </p>
        </div>
      </div>
    </div>
  )
}
