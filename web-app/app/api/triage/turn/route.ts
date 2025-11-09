export async function POST(request: Request) {
  try {
    const { session_id, message, profile } = await request.json()
    if (!session_id || !message) return new Response(JSON.stringify({ error: 'Missing session_id or message' }), { status: 400 })
    const backendUrl = process.env.BACKEND_URL || 'http://localhost:8000'
    const res = await fetch(`${backendUrl}/turn`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ session_id, message, profile }),
      cache: 'no-store',
    })
    if (!res.ok) {
      const text = await res.text()
      return new Response(JSON.stringify({ error: text || 'Backend error' }), { status: 500 })
    }
    const data = await res.json()
    return new Response(JSON.stringify(data), { status: 200, headers: { 'Content-Type': 'application/json' } })
  } catch (e: any) {
    return new Response(JSON.stringify({ error: e?.message || 'Turn failed' }), { status: 500 })
  }
}

