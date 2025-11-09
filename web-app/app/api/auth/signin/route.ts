import { findUserByEmail, verifyPassword, issueJwt, buildSessionCookie } from '@/lib/server-auth'

export async function POST(req: Request) {
  try {
    const { email, password } = await req.json()
    if (!email || !password) return new Response(JSON.stringify({ error: 'Missing email or password' }), { status: 400 })
    const user = await findUserByEmail(email)
    if (!user) return new Response(JSON.stringify({ error: 'Invalid credentials' }), { status: 401 })
    const ok = await verifyPassword(user, password)
    if (!ok) return new Response(JSON.stringify({ error: 'Invalid credentials' }), { status: 401 })
    const token = issueJwt(user)
    return new Response(JSON.stringify({ uid: user.uid, email: user.email }), {
      status: 200,
      headers: {
        'Set-Cookie': buildSessionCookie(token),
        'Content-Type': 'application/json',
        'Cache-Control': 'no-store',
      },
    })
  } catch (e: any) {
    return new Response(JSON.stringify({ error: e?.message || 'Sign in failed' }), { status: 400 })
  }
}
