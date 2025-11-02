import type React from "react"
import type { Metadata } from "next"

import { Analytics } from "@vercel/analytics/next"
import { AuthProvider } from "@/components/auth-provider"
import "./globals.css"

import { Geist_Mono, Geist, Geist_Mono as FontGeistMono, Source_Serif_4 as FontSourceSerif4 } from 'next/font/google'

// Initialize fonts
const geist = Geist({ subsets: ['latin'], weight: ["100","200","300","400","500","600","700","800","900"] })
const geistMono = FontGeistMono({ subsets: ['latin'], weight: ["100","200","300","400","500","600","700","800","900"] })
const sourceSerif4 = FontSourceSerif4({ subsets: ['latin'], weight: ["200","300","400","500","600","700","800","900"] })

export const metadata: Metadata = {
  title: "Sanare - Medical Navigator",
  description: "Intelligent health guidance and symptom assessment",
  generator: "Sanare",
}

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode
}>) {
  return (
    <html lang="en">
      <body className={`font-sans antialiased`}>
        <AuthProvider>{children}</AuthProvider>
        <Analytics />
      </body>
    </html>
  )
}
