import { clearSessionCookie } from '@/lib/server-auth'

export async function POST() {
  return new Response(JSON.stringify({ ok: true }), {
    status: 200,
    headers: {
      'Set-Cookie': clearSessionCookie(),
      'Content-Type': 'application/json',
      'Cache-Control': 'no-store',
    },
  })
}
