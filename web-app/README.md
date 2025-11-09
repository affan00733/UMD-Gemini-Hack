# Sanare - Medical Navigator

A Next.js web application for intelligent health guidance and symptom assessment.

## Setup Instructions

Follow these steps to get the web app running locally:

### 1. Install Dependencies

```bash
cd web-app
npm install
```

### 2. Configure Firebase

#### Step 2.1: Get Firebase Credentials

1. Go to [Firebase Console](https://console.firebase.google.com/)
2. Select your project (or create a new one)
3. Navigate to **Project Settings** → **General** → **Your apps** → **Web app**
4. Copy your Firebase configuration values

#### Step 2.2: Create Environment File

Create a `.env.local` file in the `web-app` directory:

```bash
touch .env.local
```

Add your Firebase credentials to `.env.local`:

```env
NEXT_PUBLIC_FIREBASE_API_KEY=your-api-key-here
NEXT_PUBLIC_FIREBASE_AUTH_DOMAIN=your-project-id.firebaseapp.com
NEXT_PUBLIC_FIREBASE_PROJECT_ID=your-project-id
NEXT_PUBLIC_FIREBASE_STORAGE_BUCKET=your-project-id.appspot.com
NEXT_PUBLIC_FIREBASE_MESSAGING_SENDER_ID=your-messaging-sender-id
NEXT_PUBLIC_FIREBASE_APP_ID=your-app-id
```

Replace the placeholder values with your actual Firebase configuration.

#### Step 2.3: Enable Authentication in Firebase Console

1. Go to [Firebase Console](https://console.firebase.google.com/) → Your Project
2. Navigate to **Authentication** → **Sign-in method**
3. Enable **Email/Password** authentication
4. Enable **Email link (passwordless sign-in)** authentication:
   - Click on "Email link (passwordless sign-in)"
   - Enable it
   - Click **Save**

#### Step 2.4: Configure Authorized Domains

1. In Firebase Console, go to **Authentication** → **Settings** → **Authorized domains**
2. Verify that `localhost` is listed (it should be by default)
3. For production, add your production domain when ready to deploy

### 3. Run the Development Server

```bash
npm run dev
```

The app will be available at [http://localhost:3000](http://localhost:3000)

### 4. Access the Application

Open your browser and navigate to:
- Main app: `http://localhost:3000`
- Authentication page: `http://localhost:3000/auth`

## Authentication Methods

The app supports two authentication methods:

- **Password Authentication**: Traditional email/password sign-in
- **Email Link Authentication**: Passwordless sign-in via magic link sent to email

Users can toggle between these methods on the authentication page.

## Troubleshooting

### Firebase Configuration Errors

If you see errors about Firebase configuration:
- Verify all environment variables in `.env.local` are correct
- Ensure there are no quotes or extra spaces in your `.env.local` file
- Restart the development server after making changes to `.env.local`

### Email Links Not Working

If email link authentication doesn't work:
- Verify "Email link (passwordless sign-in)" is enabled in Firebase Console
- Check that `localhost` is in the authorized domains list
- Check your spam/junk folder for the email
- Check the browser console (F12) for error messages

### Dependency Conflict: react@19 and vaul peer dependency
If you receive an error similar to:
```
ERESOLVE unable to resolve dependency tree
Found: react@19.x
Could not resolve dependency: peer react@^16.8 || ^17.0 || ^18.0 from vaul@0.9.9
```
This is because `vaul@0.9.9` has not yet declared support for React 19. The project is pinned to React 18 to satisfy this peer dependency.

Resolution steps (already applied in `package.json`):
- Ensure these versions are present:
  - "react": "18.3.1"
  - "react-dom": "18.3.1"
  - "next": "15.2.4"
- Remove any previous install artifacts:
  ```bash
  rm -rf node_modules package-lock.json
  npm install --legacy-peer-deps
  ```

### Node version
For reproducible installs use Node 20 LTS (some packages/tools may not yet fully support Node 24). A `.nvmrc` file is included.
```bash
nvm use
# or, if not installed locally:
nvm install 20.17.0 && nvm use
```
If you must stay on Node 24 and encounter `next: command not found`, reinstall after downgrading to Node 20.

### Missing `next` binary after install
If `npm run dev` prints `sh: next: command not found` but `node_modules/next` exists, the install may have been interrupted.
Fix:
```bash
rm -rf node_modules package-lock.json
npm install --legacy-peer-deps
# verify
ls node_modules/.bin/next
```
If still missing, create the symlink manually (temporary workaround):
```bash
ln -s ../next/dist/bin/next node_modules/.bin/next
```
Then start the dev server:
```bash
npm run dev
```

## Firebase Admin (Server-side)

To verify ID tokens securely in API routes or middleware, add these environment variables to `.env.local` (do not commit real secrets):
```env
FIREBASE_ADMIN_PROJECT_ID=encoded-copilot-476206-n0
FIREBASE_ADMIN_CLIENT_EMAIL=service-account-name@encoded-copilot-476206-n0.iam.gserviceaccount.com
FIREBASE_ADMIN_PRIVATE_KEY="-----BEGIN PRIVATE KEY-----\nREPLACE_ME\n-----END PRIVATE KEY-----\n"
```
Generate a service account in GCP/Firebase Console:
1. Go to IAM & Admin > Service Accounts
2. Create account (e.g., `firebase-admin-sdk`)
3. Grant role: Firebase Admin, or minimal roles (Firebase Auth Admin) as needed
4. Create key (JSON) and copy `client_email` and `private_key` into env vars above

In code, use `adminAuth` from `lib/firebase-admin.ts` to verify tokens:
```ts
import { adminAuth } from '@/lib/firebase-admin'
const decoded = await adminAuth.verifyIdToken(idToken)
```

For local development without a private key, you can use `gcloud auth application-default login` and omit explicit credentials (the code will fall back to `applicationDefault()`).

## Using Service Account & Application Default Credentials (No Client API Keys)

Instead of embedding Firebase web API keys, you can rely solely on Firebase Admin + server-issued session cookies.

### 1. Create a Service Account
```bash
PROJECT_ID=encoded-copilot-476206-n0
SERVICE_ACCOUNT_ID=sanare-admin-sa
SERVICE_ACCOUNT_NAME="Sanare Admin Service Account"

# Set active project
gcloud config set project "$PROJECT_ID"

# Create service account
gcloud iam service-accounts create "$SERVICE_ACCOUNT_ID" \
  --display-name "$SERVICE_ACCOUNT_NAME"

# Grant minimal roles (Auth Admin + Viewer). Adjust as needed.
gcloud projects add-iam-policy-binding "$PROJECT_ID" \
  --member="serviceAccount:$SERVICE_ACCOUNT_ID@$PROJECT_ID.iam.gserviceaccount.com" \
  --role="roles/firebaseauth.admin"

gcloud projects add-iam-policy-binding "$PROJECT_ID" \
  --member="serviceAccount:$SERVICE_ACCOUNT_ID@$PROJECT_ID.iam.gserviceaccount.com" \
  --role="roles/viewer"

# (Optional) add Firestore access if you later store data
gcloud projects add-iam-policy-binding "$PROJECT_ID" \
  --member="serviceAccount:$SERVICE_ACCOUNT_ID@$PROJECT_ID.iam.gserviceaccount.com" \
  --role="roles/datastore.user"

# Generate a JSON key (store securely, DO NOT commit)
KEY_FILE="$SERVICE_ACCOUNT_ID-key.json"
gcloud iam service-accounts keys create "$KEY_FILE" \
  --iam-account "$SERVICE_ACCOUNT_ID@$PROJECT_ID.iam.gserviceaccount.com"
```

### 2. Use Application Default Credentials Locally
You have two options:

A) Point GOOGLE_APPLICATION_CREDENTIALS at the key file:
```bash
export GOOGLE_APPLICATION_CREDENTIALS="$PWD/$KEY_FILE"
```

B) Or login with user credentials (sufficient for development):
```bash
gcloud auth application-default login
```

Firebase Admin initialization in `lib/firebase-admin.ts` will automatically use `applicationDefault()` when explicit env vars for private key are absent.

### 3. Remove Need for Client API Keys
If you want to avoid exposing client Firebase configuration entirely, you can:
- Keep only session-based auth: Users interact with a server endpoint that creates custom tokens (not implemented here yet).
- Or still use client Auth (recommended) but note: Firebase web API key is not a secret and required for SDK initialization.

Current setup still uses client Firebase for user sign in; if you remove those env vars completely, email/password or link flows will not work directly in the browser. To migrate fully server-side you would need to implement custom token minting + REST flows.

### 4. Setting Env Vars for Production Deployment (Vercel example)
Add these to Vercel project settings:
- `GOOGLE_APPLICATION_CREDENTIALS` (point to an uploaded secret file path using build time secret injection strategy) OR use key values (`FIREBASE_ADMIN_PRIVATE_KEY`, etc.)
- `FIREBASE_ADMIN_PROJECT_ID=encoded-copilot-476206-n0`

### 5. Verify Admin SDK Works
Test locally in a Node REPL:
```bash
node -e "const {getAdminAuth}=require('./lib/firebase-admin.ts'); getAdminAuth().listUsers(1).then(r=>console.log('OK'))" 2>&1 | sed 's/.*//'
```

If you see auth errors, ensure the service account has role `roles/firebaseauth.admin`.
