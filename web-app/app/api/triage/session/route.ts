export async function POST() {
  try {
    const backendUrl = process.env.BACKEND_URL || 'http://localhost:8000'
    const res = await fetch(`${backendUrl}/session`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ user_id: 'web-user' }),
      cache: 'no-store',
    })
    if (!res.ok) {
      const text = await res.text()
      return new Response(JSON.stringify({ error: text || 'Backend error' }), { status: 500 })
    }
    const data = await res.json()
    return new Response(JSON.stringify(data), { status: 200, headers: { 'Content-Type': 'application/json' } })
  } catch (e: any) {
    return new Response(JSON.stringify({ error: e?.message || 'Session init failed' }), { status: 500 })
  }
}

