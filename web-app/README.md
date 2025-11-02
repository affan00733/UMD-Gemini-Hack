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

## Available Scripts

- `npm run dev` - Start development server
- `npm run build` - Build for production
- `npm run start` - Start production server
- `npm run lint` - Run ESLint
