# UMD Gemini Hack - Sanare Medical Navigator

**Sanare** is an intelligent health guidance and symptom assessment web application built for the UMD Gemini Hackathon.

## Project Structure

```
UMD-Gemini-Hack/
└── web-app/          # Next.js web application
    ├── app/          # Next.js app router pages
    ├── components/   # React components
    ├── lib/          # Utilities and Firebase config
    └── public/       # Static assets
```

## Quick Start

The main application is located in the `web-app` directory. See the detailed setup instructions in [`web-app/README.md`](./web-app/README.md).

### Prerequisites

- Node.js 18+ and npm
- Firebase account and project

### Getting Started

1. **Navigate to the web app:**
   ```bash
   cd web-app
   ```

2. **Install dependencies:**
   ```bash
   npm install
   ```

3. **Set up Firebase:**
   - Create a `.env.local` file with your Firebase credentials
   - Enable Email/Password and Email Link authentication in Firebase Console
   - See [`web-app/README.md`](./web-app/README.md) for detailed instructions

4. **Run the development server:**
   ```bash
   npm run dev
   ```

5. **Open your browser:**
   Navigate to [http://localhost:3000](http://localhost:3000)

## Features

- 🔐 **Authentication**: Password-based and passwordless email link authentication
- 🏥 **Triage Chat**: AI-powered symptom assessment
- 📊 **Dashboard**: User health insights and history
- 👤 **Profile Management**: User profile and settings
- 🛠️ **Admin Panel**: Administrative tools and user management

## Technology Stack

- **Framework**: Next.js 16
- **Language**: TypeScript
- **Authentication**: Firebase Authentication
- **UI Components**: Radix UI + Tailwind CSS
- **AI Integration**: OpenAI/Anthropic SDK

## Repository

This is a private repository. For access or questions, contact the repository owner.

## License

This project is part of the UMD Gemini Hackathon.

