import { getAdminAuth } from '@/lib/firebase-admin'

export async function POST(request: Request) {
  try {
    const { idToken } = await request.json()
    if (!idToken) return new Response(JSON.stringify({ error: 'Missing idToken' }), { status: 400 })

    let decoded
    try {
      const adminAuth = getAdminAuth()
      decoded = await adminAuth.verifyIdToken(idToken)
    } catch (err: any) {
      return new Response(JSON.stringify({ error: 'Admin SDK not configured' }), { status: 500 })
    }

    // Build Set-Cookie header manually (cookies().set is not supported in route handlers)
    const parts = [
      `sanare_session=${encodeURIComponent(idToken)}`,
      'Path=/',
      'HttpOnly',
      'SameSite=Lax',
      process.env.NODE_ENV === 'production' ? 'Secure' : '',
      'Max-Age=86400', // 1 day
    ].filter(Boolean)
    const setCookie = parts.join('; ')

    const res = new Response(JSON.stringify({ uid: decoded.uid }), {
      status: 200,
      headers: {
        'Set-Cookie': setCookie,
        'Content-Type': 'application/json',
        'Cache-Control': 'no-store',
      },
    })
    return res
  } catch (e: any) {
    console.error('[Sanare] Session set error:', e)
    return new Response(JSON.stringify({ error: e.message || 'Internal error' }), { status: 500 })
  }
}
