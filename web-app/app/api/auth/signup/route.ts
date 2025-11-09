import { createUser, issueJwt, buildSessionCookie } from '@/lib/server-auth'

export async function POST(req: Request) {
  try {
    const { email, password } = await req.json()
    if (!email || !password) return new Response(JSON.stringify({ error: 'Missing email or password' }), { status: 400 })
    const user = await createUser(email, password)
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
    return new Response(JSON.stringify({ error: e?.message || 'Sign up failed' }), { status: 400 })
  }
}

