import { getAdminApp, getFirebaseAdminDiagnostics } from '@/lib/firebase-admin'
import { getFirestore } from 'firebase-admin/firestore'

export async function GET() {
  const results: Record<string, any> = { ok: false }
  try {
    const app = getAdminApp()
    const diag = getFirebaseAdminDiagnostics()
    results.projectId = diag.projectId
    results.credentialType = diag.credentialSource
    results.enforceSA = diag.enforceSA
    results.credsPath = diag.credsPath

    // Firestore read/write smoke test
    const db = getFirestore(app)
    const docRef = db.collection('_healthChecks').doc()
    const payload = { ts: Date.now(), rand: Math.random().toString(36).slice(2) }
    await docRef.set(payload)
    const fetched = await docRef.get()
    results.firestoreWrite = fetched.exists && fetched.data()?.rand === payload.rand

    results.ok = true
  } catch (e: any) {
    const msg = e?.message || String(e)
    results.error = msg
    // Helpful hints on common errors
    if (/PERMISSION_DENIED|has not been used|is disabled|IAM|permission denied/i.test(msg)) {
      results.hints = [
        `Ensure Firestore API is enabled for ${process.env.FIREBASE_ADMIN_PROJECT_ID || process.env.GCLOUD_PROJECT || process.env.GOOGLE_CLOUD_PROJECT || 'encoded-copilot-476206-n0'}`,
        'gcloud services enable firestore.googleapis.com --project <PROJECT_ID>',
        'Verify the service account has roles/firestore.user (or suitable) and project access',
      ]
    }
  }
  return new Response(JSON.stringify(results), {
    status: results.ok ? 200 : 500,
    headers: {
      'Content-Type': 'application/json',
      'Cache-Control': 'no-store',
    },
  })
}
