import { cookies } from 'next/headers'
import { verifyJwt } from '@/lib/server-auth'

export async function GET() {
  const cookieStore = await cookies()
  const cookie = cookieStore.get('sanare_session')?.value
  if (!cookie) return new Response(JSON.stringify({ user: null }), { status: 200, headers: { 'Content-Type': 'application/json' } })
  const decoded = verifyJwt(cookie)
  if (!decoded) return new Response(JSON.stringify({ user: null }), { status: 200, headers: { 'Content-Type': 'application/json' } })
  return new Response(JSON.stringify({ user: { uid: decoded.uid, email: decoded.email } }), { status: 200, headers: { 'Content-Type': 'application/json' } })
}
