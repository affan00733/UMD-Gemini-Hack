"use client"

import Link from "next/link"
import { Button } from "@/components/ui/button"
import { useRouter } from "next/navigation"

export default function Home() {
  const router = useRouter()

  return (
    <main className="min-h-screen bg-background flex flex-col">
      <header className="sticky top-0 z-40 bg-white/80 backdrop-blur border-b border-slate-200 transition-all">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4 flex items-center justify-between">
          <div className="flex items-center gap-3 cursor-pointer hover:opacity-80 transition-opacity">
            <div className="w-10 h-10 rounded-full bg-indigo-600 flex items-center justify-center">
              <span className="text-lg font-bold text-white">S</span>
            </div>
            <h1 className="text-2xl font-light tracking-wide text-slate-900">Sanare</h1>
          </div>
          <nav className="hidden md:flex gap-8 items-center">
            <Link
              href="#features"
              className="text-sm text-slate-600 hover:text-slate-900 transition-colors font-medium"
            >
              Features
            </Link>
            <Link
              href="#how-it-works"
              className="text-sm text-slate-600 hover:text-slate-900 transition-colors font-medium"
            >
              How it Works
            </Link>
            <Link href="/auth" className="text-sm text-slate-600 hover:text-slate-900 transition-colors font-medium">
              Sign In
            </Link>
          </nav>
        </div>
      </header>

      <section className="relative flex-1 flex flex-col items-center justify-center px-4 sm:px-6 lg:px-8 pt-20 pb-24 max-w-7xl mx-auto w-full">
        {/* Gradient background */}
        <div className="absolute inset-0 -z-10 bg-gradient-to-b from-indigo-50 via-white to-white opacity-60" />

        <div className="text-center max-w-3xl">
          <h2 className="text-5xl sm:text-6xl lg:text-7xl font-light leading-tight text-slate-900 mb-6 font-serif text-balance">
            Live Better,
            <br />
            Every Day
          </h2>

          <p className="text-lg text-slate-600 mb-10 font-light leading-relaxed max-w-prose mx-auto text-balance">
            We combine science and empathy to guide you through your health journey — confidently, clearly, and calmly.
          </p>

          <div className="flex flex-col sm:flex-row gap-4 justify-center mb-12">
            <Link href="/auth?mode=signup">
              <Button
                size="lg"
                className="w-full sm:w-auto bg-indigo-600 hover:bg-indigo-700 text-white font-semibold rounded-xl px-8 py-3 transition-all hover:shadow-lg"
              >
                Begin My Assessment
              </Button>
            </Link>
            <Link href="#features">
              <Button
                size="lg"
                variant="outline"
                className="w-full sm:w-auto border-slate-300 text-slate-900 hover:bg-slate-50 bg-white rounded-xl px-8 py-3 transition-all"
              >
                Learn More
              </Button>
            </Link>
          </div>

          <div className="flex flex-col items-center gap-4">
            <p className="text-xs text-slate-500 font-medium tracking-wide">BACKED BY TRUSTED MEDICAL SOURCES</p>
            <div className="flex justify-center items-center gap-8 flex-wrap opacity-60 hover:opacity-80 transition-opacity">
              <div className="text-xs font-semibold text-slate-600">CDC</div>
              <div className="w-px h-6 bg-slate-300" />
              <div className="text-xs font-semibold text-slate-600">NIH</div>
              <div className="w-px h-6 bg-slate-300" />
              <div className="text-xs font-semibold text-slate-600">Mayo Clinic</div>
              <div className="w-px h-6 bg-slate-300" />
              <div className="text-xs font-semibold text-slate-600">PubMed</div>
            </div>
          </div>
        </div>

        <div
          className="mt-24 w-full max-w-2xl bg-white rounded-2xl border border-slate-200 p-8 hover:shadow-md transition-all cursor-pointer hover:-translate-y-1"
          onClick={() => router.push("/triage")}
        >
          <div className="flex items-start gap-4">
            <div className="w-12 h-12 rounded-full bg-emerald-100 flex items-center justify-center flex-shrink-0">
              <svg className="w-6 h-6 text-emerald-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={1.5}
                  d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"
                />
              </svg>
            </div>
            <div className="flex-1">
              <h3 className="font-semibold text-slate-900 text-lg mb-1">Not feeling well?</h3>
              <p className="text-slate-600 text-sm mb-3">
                Try our 30-second triage assessment to understand your symptoms better.
              </p>
              <div className="inline-flex items-center gap-2 text-emerald-600 font-medium text-sm hover:gap-3 transition-all">
                Start Quick Check
                <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
                </svg>
              </div>
            </div>
          </div>
        </div>
      </section>

      <section id="features" className="w-full bg-white py-24 px-4 sm:px-6 lg:px-8">
        <div className="max-w-7xl mx-auto">
          <div className="text-center mb-16">
            <h2 className="text-4xl font-light text-slate-900 font-serif mb-4">How Sanare Works</h2>
            <p className="text-slate-600 max-w-2xl mx-auto">
              Designed to be intuitive, supportive, and empowering at every step
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-8">
            <div className="rounded-2xl border border-slate-200 bg-white p-8 hover:shadow-md transition-all hover:-translate-y-1 hover:border-indigo-200">
              <div className="w-14 h-14 rounded-full bg-gradient-to-br from-indigo-100 to-indigo-50 flex items-center justify-center mb-6">
                <svg className="w-7 h-7 text-indigo-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M13 10V3L4 14h7v7l9-11h-7z" />
                </svg>
              </div>
              <h3 className="font-serif text-xl font-semibold text-slate-900 mb-3">Smart Guidance</h3>
              <p className="text-sm text-slate-600 leading-relaxed">
                Personalized symptom assessment powered by AI to help you understand what's happening
              </p>
            </div>

            <div className="rounded-2xl border border-slate-200 bg-white p-8 hover:shadow-md transition-all hover:-translate-y-1 hover:border-indigo-200">
              <div className="w-14 h-14 rounded-full bg-gradient-to-br from-indigo-100 to-indigo-50 flex items-center justify-center mb-6">
                <svg className="w-7 h-7 text-indigo-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={1.5}
                    d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z"
                  />
                </svg>
              </div>
              <h3 className="font-serif text-xl font-semibold text-slate-900 mb-3">Track Progress</h3>
              <p className="text-sm text-slate-600 leading-relaxed">
                View all your assessments and recommendations in one clear, organized dashboard
              </p>
            </div>

            <div className="rounded-2xl border border-slate-200 bg-white p-8 hover:shadow-md transition-all hover:-translate-y-1 hover:border-indigo-200">
              <div className="w-14 h-14 rounded-full bg-gradient-to-br from-indigo-100 to-indigo-50 flex items-center justify-center mb-6">
                <svg className="w-7 h-7 text-indigo-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path
                    strokeLinecap="round"
                    strokeLinejoin="round"
                    strokeWidth={1.5}
                    d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z"
                  />
                </svg>
              </div>
              <h3 className="font-serif text-xl font-semibold text-slate-900 mb-3">Your Health</h3>
              <p className="text-sm text-slate-600 leading-relaxed">
                Keep your medical history organized and accessible whenever you need it most
              </p>
            </div>
          </div>
        </div>
      </section>

      <footer className="border-t border-slate-200 bg-slate-50 mt-20 w-full">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-16">
          <div className="grid grid-cols-1 md:grid-cols-3 gap-12 mb-12">
            <div>
              <div className="flex items-center gap-2 mb-4">
                <div className="w-8 h-8 rounded-full bg-indigo-600 flex items-center justify-center">
                  <span className="text-sm font-bold text-white">S</span>
                </div>
                <span className="font-light text-lg text-slate-900">Sanare</span>
              </div>
              <p className="text-sm text-slate-600 leading-relaxed">
                An AI-powered medical navigator providing symptom insights and evidence-based next steps.
              </p>
            </div>
            <div>
              <h4 className="font-semibold text-slate-900 mb-4 text-sm">Quick Links</h4>
              <div className="space-y-2">
                <Link href="#features" className="text-sm text-slate-600 hover:text-slate-900 transition-colors block">
                  Features
                </Link>
                <Link href="/resources" className="text-sm text-slate-600 hover:text-slate-900 transition-colors block">
                  Resources
                </Link>
                <Link href="/auth" className="text-sm text-slate-600 hover:text-slate-900 transition-colors block">
                  Sign In
                </Link>
              </div>
            </div>
            <div>
              <h4 className="font-semibold text-slate-900 mb-4 text-sm">Legal</h4>
              <div className="space-y-2">
                <Link href="#" className="text-sm text-slate-600 hover:text-slate-900 transition-colors block">
                  Privacy Policy
                </Link>
                <Link href="#" className="text-sm text-slate-600 hover:text-slate-900 transition-colors block">
                  Terms of Service
                </Link>
                <Link href="#" className="text-sm text-slate-600 hover:text-slate-900 transition-colors block">
                  Accessibility
                </Link>
              </div>
            </div>
          </div>

          <div className="border-t border-slate-200 pt-8 text-center text-sm text-slate-600">
            <p className="font-light">
              This app provides general health information and should not replace professional medical advice.
            </p>
            <p className="mt-3 font-light text-xs opacity-75">© 2025 Sanare. All rights reserved.</p>
          </div>
        </div>
      </footer>
    </main>
  )
}
