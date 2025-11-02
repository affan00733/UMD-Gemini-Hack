"use client"

import type React from "react"
import { useState, useEffect } from "react"
import { useRouter, useSearchParams } from "next/navigation"
import { 
  signInWithEmailAndPassword, 
  createUserWithEmailAndPassword,
  sendSignInLinkToEmail,
  isSignInWithEmailLink,
  signInWithEmailLink
} from "firebase/auth"
import { auth } from "@/lib/firebase"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"

export default function AuthPage() {
  const router = useRouter()
  const searchParams = useSearchParams()
  const mode = searchParams.get("mode") || "signin"
  const [isLogin, setIsLogin] = useState(mode !== "signup")
  const [authMethod, setAuthMethod] = useState<"password" | "emailLink">("password")
  const [email, setEmail] = useState("")
  const [password, setPassword] = useState("")
  const [confirmPassword, setConfirmPassword] = useState("")
  const [error, setError] = useState("")
  const [loading, setLoading] = useState(false)
  const [emailLinkSent, setEmailLinkSent] = useState(false)

  // Check if user arrived via email link
  useEffect(() => {
    const checkEmailLink = async () => {
      if (isSignInWithEmailLink(auth, window.location.href)) {
        const emailFromStorage = window.localStorage.getItem("emailForSignIn")
        if (emailFromStorage) {
          try {
            setLoading(true)
            await signInWithEmailLink(auth, emailFromStorage, window.location.href)
            window.localStorage.removeItem("emailForSignIn")
            router.push("/dashboard")
          } catch (err: any) {
            console.error("[Sanare] Email link sign-in error:", err)
            let errorMessage = "An error occurred"
            if (err.code) {
              const code = err.code.replace("auth/", "")
              errorMessage = code.replace(/-/g, " ")
            } else if (err.message) {
              errorMessage = err.message
            }
            setError(errorMessage)
            setLoading(false)
          }
        } else {
          // Email not found in storage - user opened link on different device
          // Ask user to enter their email to complete sign-in
          setAuthMethod("emailLink")
          setIsLogin(true) // Assume sign-in since we're completing a link
          setError("Please enter your email address to complete sign in")
        }
      }
    }
    checkEmailLink()
  }, [router])

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setError("")
    setLoading(true)

    try {
      if (authMethod === "emailLink") {
        // Passwordless authentication with email link
        // Check if we're completing a sign-in from an email link
        if (isSignInWithEmailLink(auth, window.location.href)) {
          // User is completing sign-in from email link (likely different device)
          await signInWithEmailLink(auth, email, window.location.href)
          window.localStorage.removeItem("emailForSignIn")
          router.push("/dashboard")
        } else {
          // Sending new email link
          // Important: The URL must be from an authorized domain in Firebase Console
          // Validate email and auth before proceeding
          if (!email || !email.includes('@')) {
            throw new Error('Please enter a valid email address')
          }
          
          const currentUrl = window.location.origin
          // Ensure we have a complete, valid URL
          const redirectUrl = `${currentUrl}/auth`
          
          const actionCodeSettings = {
            url: redirectUrl,
            handleCodeInApp: true, // For web apps, must be true
          }
          
          // Save email for verification when user returns (in case they use same device)
          window.localStorage.setItem("emailForSignIn", email)
          
          console.log("[Sanare] Sending email link to:", email)
          console.log("[Sanare] Action URL:", actionCodeSettings.url)
          console.log("[Sanare] Auth object:", auth)
          
          await sendSignInLinkToEmail(auth, email, actionCodeSettings)
          setEmailLinkSent(true)
          setLoading(false)
        }
      } else {
        // Password-based authentication
        if (isLogin) {
          await signInWithEmailAndPassword(auth, email, password)
        } else {
          if (password !== confirmPassword) {
            setError("Passwords do not match")
            setLoading(false)
            return
          }
          await createUserWithEmailAndPassword(auth, email, password)
        }
        router.push("/dashboard")
      }
    } catch (err: any) {
      console.error("[Sanare] Authentication error:", err)
      let errorMessage = "An error occurred"
      
      if (err.code) {
        // Parse Firebase error codes
        const code = err.code.replace("auth/", "")
        switch (code) {
          case "invalid-email":
            errorMessage = "Invalid email address"
            break
          case "user-disabled":
            errorMessage = "This account has been disabled"
            break
          case "configuration-not-found":
            errorMessage = "Email link authentication is not configured. Please enable it in Firebase Console."
            break
          case "unauthorized-domain":
            errorMessage = "This domain is not authorized. Please add it in Firebase Console → Authentication → Settings → Authorized domains"
            break
          case "invalid-action-code":
            errorMessage = "Invalid or expired link"
            break
          default:
            errorMessage = code.replace(/-/g, " ")
        }
      } else if (err.message) {
        errorMessage = err.message
      }
      
      setError(errorMessage)
      setLoading(false)
      setEmailLinkSent(false)
    }
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-background via-background to-muted flex items-center justify-center px-4">
      <Card className="w-full max-w-md">
        <CardHeader className="text-center">
          <div className="flex justify-center mb-4">
            <div className="w-12 h-12 rounded-lg bg-gradient-to-br from-primary to-accent flex items-center justify-center">
              <svg className="w-7 h-7 text-primary-foreground" fill="currentColor" viewBox="0 0 20 20">
                <path d="M10.894 2.553a.75.75 0 00-1.788 0l-7 140a.75.75 0 001.721.813l1.07-4.084h5.034l1.07 4.084a.75.75 0 001.721-.813l-7-140z" />
              </svg>
            </div>
          </div>
          <CardTitle>{isLogin ? "Sign In to Sanare" : "Create Your Account"}</CardTitle>
          <CardDescription>{isLogin ? "Access your health assessments" : "Start your health journey"}</CardDescription>
        </CardHeader>

        <CardContent>
          {emailLinkSent ? (
            <div className="space-y-4 text-center">
              <div className="bg-primary/10 text-primary rounded-lg p-4">
                <svg className="w-12 h-12 mx-auto mb-2" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M3 8l7.89 5.26a2 2 0 002.22 0L21 8M5 19h14a2 2 0 002-2V7a2 2 0 00-2-2H5a2 2 0 00-2 2v10a2 2 0 002 2z" />
                </svg>
                <h3 className="font-semibold mb-2">Check your email</h3>
                <p className="text-sm text-muted-foreground">
                  We've sent a sign-in link to <strong>{email}</strong>
                </p>
                <p className="text-xs text-muted-foreground mt-2">
                  Click the link in the email to {isLogin ? "sign in" : "complete your registration"}
                </p>
              </div>
              <Button
                onClick={() => {
                  setEmailLinkSent(false)
                  setEmail("")
                }}
                variant="outline"
                className="w-full"
              >
                Use a different email
              </Button>
            </div>
          ) : (
            <>
              <div className="flex gap-2 mb-4 p-1 bg-muted rounded-lg">
                <button
                  type="button"
                  onClick={() => {
                    setAuthMethod("password")
                    setError("")
                  }}
                  className={`flex-1 py-2 px-3 rounded-md text-sm font-medium transition-colors ${
                    authMethod === "password"
                      ? "bg-background text-foreground shadow-sm"
                      : "text-muted-foreground hover:text-foreground"
                  }`}
                >
                  Password
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setAuthMethod("emailLink")
                    setError("")
                  }}
                  className={`flex-1 py-2 px-3 rounded-md text-sm font-medium transition-colors ${
                    authMethod === "emailLink"
                      ? "bg-background text-foreground shadow-sm"
                      : "text-muted-foreground hover:text-foreground"
                  }`}
                >
                  Email Link
                </button>
              </div>

              <form onSubmit={handleSubmit} className="space-y-4">
                {error && <div className="bg-destructive/10 text-destructive rounded-lg p-3 text-sm">{error}</div>}

                <div>
                  <label className="text-sm font-medium text-foreground">Email</label>
                  <Input
                    type="email"
                    placeholder="your@email.com"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    required
                    className="mt-1"
                  />
                </div>

                {authMethod === "password" && (
                  <>
                    <div>
                      <label className="text-sm font-medium text-foreground">Password</label>
                      <Input
                        type="password"
                        placeholder="••••••••"
                        value={password}
                        onChange={(e) => setPassword(e.target.value)}
                        required
                        className="mt-1"
                      />
                    </div>

                    {!isLogin && (
                      <div>
                        <label className="text-sm font-medium text-foreground">Confirm Password</label>
                        <Input
                          type="password"
                          placeholder="••••••••"
                          value={confirmPassword}
                          onChange={(e) => setConfirmPassword(e.target.value)}
                          required
                          className="mt-1"
                        />
                      </div>
                    )}
                  </>
                )}

                {authMethod === "emailLink" && (
                  <div className="bg-muted/50 rounded-lg p-3 text-sm text-muted-foreground">
                    We'll send you a secure link to {isLogin ? "sign in" : "create your account"} - no password needed!
                  </div>
                )}

                <Button
                  type="submit"
                  disabled={loading}
                  className="w-full bg-primary hover:bg-primary/90 text-primary-foreground"
                >
                  {loading 
                    ? "Loading..." 
                    : authMethod === "emailLink"
                    ? isLogin 
                      ? "Send Sign In Link" 
                      : "Send Sign Up Link"
                    : isLogin 
                      ? "Sign In" 
                      : "Create Account"}
                </Button>
              </form>
            </>
          )}

          <div className="mt-4 text-center">
            <button
              onClick={() => setIsLogin(!isLogin)}
              className="text-sm text-muted-foreground hover:text-foreground transition-colors"
            >
              {isLogin ? "Don't have an account? " : "Already have an account? "}
              <span className="font-semibold text-accent">{isLogin ? "Sign Up" : "Sign In"}</span>
            </button>
          </div>

          <p className="text-xs text-muted-foreground text-center mt-6">
            By continuing, you agree to our Terms of Service and Privacy Policy
          </p>
        </CardContent>
      </Card>
    </div>
  )
}
