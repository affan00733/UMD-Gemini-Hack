import { cert, getApps, initializeApp, type App } from 'firebase-admin/app'
// Remove applicationDefault import to forbid ADC usage
import { getAuth } from 'firebase-admin/auth'
import fs from 'node:fs'
import path from 'node:path'

// Ensure private key formatting (replace escaped newlines if present)
function normalizePrivateKey(key?: string) {
  if (!key) return undefined
  return key.replace(/\\n/g, '\n')
}

const DEFAULT_PROJECT_ID = 'encoded-copilot-476206-n0'
// Allow overriding intended project (explicit) but we always use SA JSON values; explicit used for mismatch warning
const explicitProjectId = process.env.FIREBASE_ADMIN_PROJECT_ID || process.env.GCLOUD_PROJECT || process.env.GOOGLE_CLOUD_PROJECT || DEFAULT_PROJECT_ID
// Force service account usage only
const enforceSA = true
let adminApp: App | undefined
let credentialSource: string | undefined
const credsPathEnv = process.env.FIREBASE_ADMIN_CREDENTIALS_PATH || process.env.GOOGLE_APPLICATION_CREDENTIALS
// Remove env var key fallback variables
const EXPECTED_FILENAME = 'sanare-admin-sa-key.json'

function resolveCredsPath(p?: string) {
  if (!p) return undefined
  // Support relative paths (e.g., ../sanare-admin-sa-key.json) from Next.js app dir
  if (!path.isAbsolute(p)) return path.resolve(process.cwd(), p)
  return p
}

function fromServiceAccountFile(): { projectId?: string; clientEmail?: string; privateKey?: string; source?: string } | null {
  const p = resolveCredsPath(credsPathEnv)
  if (!p) return null
  const base = path.basename(p)
  if (base !== EXPECTED_FILENAME && process.env.NODE_ENV !== 'production') {
    console.warn(`[Firebase Admin] Service account file basename (${base}) differs from expected (${EXPECTED_FILENAME}). Using provided path: ${p}`)
  }
  try {
    const raw = fs.readFileSync(p, 'utf8')
    const json = JSON.parse(raw)
    const clientEmail = json.client_email as string | undefined
    const privateKey = normalizePrivateKey(json.private_key as string | undefined)
    const proj = (json.project_id as string | undefined) || explicitProjectId
    if (clientEmail && privateKey) {
      return { projectId: proj, clientEmail, privateKey, source: p }
    }
  } catch (e) {
    console.warn('[Firebase Admin] Failed to read service account file from', p, e)
  }
  return null
}

export function getAdminApp() {
  if (adminApp) return adminApp
  if (!getApps().length) {
    const sa = fromServiceAccountFile()
    if (!sa) {
      throw new Error(`[Firebase Admin] Service account JSON required at path ${credsPathEnv || '(unset)'}; expected file named ${EXPECTED_FILENAME}.`)
    }
    credentialSource = `service-account-file:${sa.source}`
    adminApp = initializeApp({ credential: cert({ projectId: sa.projectId || explicitProjectId, clientEmail: sa.clientEmail!, privateKey: sa.privateKey! }), projectId: sa.projectId || explicitProjectId })
    if (process.env.NODE_ENV !== 'production') {
      console.log('[Firebase Admin] Initialized with service account file', { projectId: adminApp.options.projectId, source: sa.source })
    }
    // Mismatch guard: block if SA project differs from intended
    const usedProjectId = (adminApp.options as any).projectId
    if (usedProjectId && explicitProjectId && usedProjectId !== explicitProjectId) {
      const msg = `[Firebase Admin] Service account project (${usedProjectId}) differs from intended (${explicitProjectId}). Refusing to start with wrong project.`
      const fix = `Fix: generate a service account key for project ${explicitProjectId} and set GOOGLE_APPLICATION_CREDENTIALS or FIREBASE_ADMIN_CREDENTIALS_PATH to that JSON. Current path: ${credsPathEnv || '(unset)'} (resolved source: ${sa.source})`
      throw new Error(`${msg}\n${fix}`)
    }
  } else {
    adminApp = getApps()[0]
    credentialSource = credentialSource || 'reused-existing-app'
  }
  return adminApp!
}

export function getFirebaseAdminDiagnostics() {
  const app = getAdminApp()
  return {
    projectId: (app.options as any).projectId,
    credentialSource,
    enforceSA,
    credsPath: credsPathEnv || null,
  }
}

export function getAdminAuth() {
  return getAuth(getAdminApp())
}

// Helper to verify ID token (called in server actions / route handlers)
export async function verifyIdToken(idToken: string) {
  try {
    const auth = getAdminAuth()
    const decoded = await auth.verifyIdToken(idToken)
    return decoded
  } catch (err) {
    if (process.env.NODE_ENV !== 'production') {
      console.warn('[Firebase Admin] verifyIdToken failed', err)
    }
    return null
  }
}
