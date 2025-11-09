import { getAdminApp } from '@/lib/firebase-admin'
import { getAuth } from 'firebase-admin/auth'

export async function GET() {
  try {
    const app = getAdminApp()
    const options = (app as any).options || {}
    const projectId = options.projectId || process.env.FIREBASE_ADMIN_PROJECT_ID || process.env.GCLOUD_PROJECT
    const credentialInfo: any = {}
    // Attempt to surface whether cert credentials were used
    try {
      credentialInfo.type = (app as any).credential?.constructor?.name
      // Some credential objects have an internal JSON
      const internal = (app as any).credential as any
      if (internal?.cert) {
        credentialInfo.certEmail = internal.cert.clientEmail
        credentialInfo.certProjectId = internal.cert.projectId
      }
    } catch {}
    return new Response(JSON.stringify({ projectId, credentialInfo }), { status: 200, headers: { 'Content-Type': 'application/json' } })
  } catch (e: any) {
    return new Response(JSON.stringify({ error: e?.message || 'Failed to inspect admin app' }), { status: 500 })
  }
}

