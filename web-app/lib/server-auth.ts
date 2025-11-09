import { getAdminApp } from './firebase-admin'
import { getFirestore } from 'firebase-admin/firestore'
import bcrypt from 'bcryptjs'
import jwt from 'jsonwebtoken'

const JWT_SECRET = process.env.AUTH_JWT_SECRET || 'dev-insecure-secret-change'
const TOKEN_EXP_SECONDS = 60 * 60 * 24 // 1 day

interface StoredUser {
  uid: string
  email: string
  passwordHash: string
  createdAt: string
}

function usersCollection() {
  const db = getFirestore(getAdminApp())
  return db.collection('users')
}

export async function findUserByEmail(email: string): Promise<StoredUser | null> {
  const snap = await usersCollection().where('email', '==', email).limit(1).get()
  if (snap.empty) return null
  return snap.docs[0].data() as StoredUser
}

export async function createUser(email: string, password: string): Promise<StoredUser> {
  const existing = await findUserByEmail(email)
  if (existing) throw new Error('Email already registered')
  const uid = crypto.randomUUID()
  const passwordHash = await bcrypt.hash(password, 12)
  const user: StoredUser = { uid, email, passwordHash, createdAt: new Date().toISOString() }
  await usersCollection().doc(uid).set(user)
  return user
}

export async function verifyPassword(user: StoredUser, password: string) {
  return bcrypt.compare(password, user.passwordHash)
}

export function issueJwt(user: StoredUser) {
  return jwt.sign({ uid: user.uid, email: user.email }, JWT_SECRET, { expiresIn: TOKEN_EXP_SECONDS })
}

export function verifyJwt(token: string) {
  try {
    return jwt.verify(token, JWT_SECRET) as { uid: string; email: string; iat: number; exp: number }
  } catch {
    return null
  }
}

export function buildSessionCookie(token: string) {
  const parts = [
    `sanare_session=${encodeURIComponent(token)}`,
    'Path=/',
    'HttpOnly',
    'SameSite=Lax',
    process.env.NODE_ENV === 'production' ? 'Secure' : '',
    `Max-Age=${TOKEN_EXP_SECONDS}`,
  ].filter(Boolean)
  return parts.join('; ')
}

export function clearSessionCookie() {
  const parts = [
    'sanare_session=',
    'Path=/',
    'HttpOnly',
    'SameSite=Lax',
    process.env.NODE_ENV === 'production' ? 'Secure' : '',
    'Max-Age=0',
    'Expires=Thu, 01 Jan 1970 00:00:00 GMT',
  ].filter(Boolean)
  return parts.join('; ')
}

