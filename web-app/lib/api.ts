// Minimal client for the FastAPI backend
export type DifferentialItem = {
  condition: string
  likelihood: string
  rationale: string[]
  red_flags_hit?: string[]
  next_steps?: string[]
}

export type Citation = { label: string; url: string }

export type TriageResponse = {
  differential: DifferentialItem[]
  urgency: "urgent" | "routine" | "self-care" | "call-emergency" | string
  do_now: string[]
  what_to_track: string[]
  questions_for_doctor: string[]
  citations: Citation[]
  disclaimer: string
  assumptions?: string[]
  timestamp?: number
}

export const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000"

export async function triage(query: string, locale: string = "en"): Promise<TriageResponse> {
  const res = await fetch(`${API_BASE}/v1/triage`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ query, locale }),
  })
  if (!res.ok) {
    const text = await res.text()
    throw new Error(`Backend error ${res.status}: ${text}`)
  }
  return (await res.json()) as TriageResponse
}

export async function search(q: string, k = 8) {
  const res = await fetch(`${API_BASE}/v1/search?q=${encodeURIComponent(q)}&k=${k}`)
  if (!res.ok) throw new Error(`Search failed`)
  return res.json()
}

export async function saveProfile(profile: Record<string, unknown>) {
  const res = await fetch(`${API_BASE}/v1/profile`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(profile),
  })
  if (!res.ok) throw new Error(`Profile save failed`)
  return res.json()
}

