export async function POST(request: Request) {
  try {
    const { history, locale, uid } = await request.json()
    const backendUrl = process.env.BACKEND_URL || 'http://localhost:8000'
    const res = await fetch(`${backendUrl}/triage`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ history, locale: locale || 'en', uid }),
      cache: 'no-store',
    })
    if (!res.ok) {
      const text = await res.text()
      return new Response(JSON.stringify({ error: text || 'Backend error' }), { status: 500 })
    }
    const data = await res.json()
    return new Response(JSON.stringify(data), { status: 200, headers: { 'Content-Type': 'application/json' } })
  } catch (e: any) {
    return new Response(JSON.stringify({ error: e?.message || 'Request failed' }), { status: 500 })
  }
}
