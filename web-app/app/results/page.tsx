"use client"

import { useAuth } from "@/lib/auth-context"
import { useRouter } from "next/navigation"
import { useEffect, useState } from "react"
import Link from "next/link"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"

interface AssessmentResult {
  id: string
  date: string
  symptoms: string[]
  urgencyLevel: "low" | "moderate" | "high" | "critical"
  recommendation: string
  followUpSuggested: boolean
}

export default function ResultsPage() {
  const { user, loading } = useAuth()
  const router = useRouter()
  const [results, setResults] = useState<AssessmentResult[]>([])
  const [selectedResult, setSelectedResult] = useState<AssessmentResult | null>(null)
  const [isLoading, setIsLoading] = useState(true)

  useEffect(() => {
    if (!loading && !user) {
      router.push("/auth")
    }
  }, [user, loading, router])

  useEffect(() => {
    // Simulate loading previous assessment results
    setTimeout(() => {
      setResults([
        {
          id: "1",
          date: new Date(Date.now() - 2 * 24 * 60 * 60 * 1000).toLocaleDateString(),
          symptoms: ["Mild headache", "Fatigue"],
          urgencyLevel: "low",
          recommendation: "Rest and hydration recommended. Monitor for symptom changes.",
          followUpSuggested: false,
        },
        {
          id: "2",
          date: new Date(Date.now() - 7 * 24 * 60 * 60 * 1000).toLocaleDateString(),
          symptoms: ["Sore throat", "Low fever"],
          urgencyLevel: "moderate",
          recommendation: "Possible viral infection. Consult with healthcare provider if symptoms persist.",
          followUpSuggested: true,
        },
        {
          id: "3",
          date: new Date(Date.now() - 14 * 24 * 60 * 60 * 1000).toLocaleDateString(),
          symptoms: ["Persistent cough"],
          urgencyLevel: "moderate",
          recommendation: "Consider seeing a primary care physician for persistent cough evaluation.",
          followUpSuggested: true,
        },
      ])
      setSelectedResult({
        id: "1",
        date: new Date(Date.now() - 2 * 24 * 60 * 60 * 1000).toLocaleDateString(),
        symptoms: ["Mild headache", "Fatigue"],
        urgencyLevel: "low",
        recommendation: "Rest and hydration recommended. Monitor for symptom changes.",
        followUpSuggested: false,
      })
      setIsLoading(false)
    }, 800)
  }, [])

  if (loading || isLoading) {
    return (
      <div className="min-h-screen bg-background flex items-center justify-center">
        <div className="animate-spin">
          <div className="w-12 h-12 border-4 border-muted rounded-full border-t-primary" />
        </div>
      </div>
    )
  }

  if (!user) {
    return null
  }

  const getUrgencyColor = (level: string) => {
    switch (level) {
      case "critical":
        return "bg-destructive/20 text-destructive border-destructive/30"
      case "high":
        return "bg-orange-100/20 text-orange-700 border-orange-200/30"
      case "moderate":
        return "bg-yellow-100/20 text-yellow-700 border-yellow-200/30"
      case "low":
        return "bg-green-100/20 text-green-700 border-green-200/30"
      default:
        return "bg-muted text-muted-foreground border-border"
    }
  }

  return (
    <div className="min-h-screen bg-background">
      {/* Navigation Header */}
      <div className="border-b border-border bg-card/50 backdrop-blur-sm sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4 flex items-center justify-between">
          <Link href="/dashboard" className="flex items-center gap-2 hover:opacity-80 transition-opacity">
            <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-primary to-accent flex items-center justify-center">
              <svg className="w-5 h-5 text-primary-foreground" fill="currentColor" viewBox="0 0 20 20">
                <path d="M10.894 2.553a.75.75 0 00-1.788 0l-7 140a.75.75 0 001.721.813l1.07-4.084h5.034l1.07 4.084a.75.75 0 001.721-.813l-7-140z" />
              </svg>
            </div>
            <span className="text-xl font-bold text-foreground">Sanare</span>
          </Link>
          <Link href="/dashboard">
            <Button variant="ghost">Back to Dashboard</Button>
          </Link>
        </div>
      </div>

      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
        <div className="mb-8">
          <h2 className="text-3xl font-bold text-foreground mb-2">Your Assessment Results</h2>
          <p className="text-muted-foreground">View your health assessment history and medical recommendations</p>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Results List */}
          <div className="lg:col-span-1">
            <Card className="h-full">
              <CardHeader>
                <CardTitle className="text-lg">Assessment History</CardTitle>
                <CardDescription>Your previous assessments</CardDescription>
              </CardHeader>
              <CardContent>
                <div className="space-y-3">
                  {results.map((result) => (
                    <button
                      key={result.id}
                      onClick={() => setSelectedResult(result)}
                      className={`w-full text-left p-3 rounded-lg border transition-all ${
                        selectedResult?.id === result.id
                          ? "bg-primary/10 border-primary"
                          : "bg-card border-border hover:border-primary/50"
                      }`}
                    >
                      <div className="flex items-start justify-between gap-2">
                        <div className="flex-1 min-w-0">
                          <p className="font-medium text-sm text-foreground">{result.date}</p>
                          <p className="text-xs text-muted-foreground truncate">{result.symptoms[0]}</p>
                        </div>
                        <Badge
                          variant="outline"
                          className={`text-xs whitespace-nowrap ${getUrgencyColor(result.urgencyLevel)}`}
                        >
                          {result.urgencyLevel}
                        </Badge>
                      </div>
                    </button>
                  ))}
                </div>

                <Link href="/triage" className="block mt-4">
                  <Button className="w-full bg-primary hover:bg-primary/90 text-primary-foreground">
                    Start New Assessment
                  </Button>
                </Link>
              </CardContent>
            </Card>
          </div>

          {/* Results Detail */}
          <div className="lg:col-span-2">
            {selectedResult && (
              <Card>
                <CardHeader>
                  <div className="flex items-start justify-between">
                    <div>
                      <CardTitle>Assessment from {selectedResult.date}</CardTitle>
                      <CardDescription>Complete assessment details and recommendations</CardDescription>
                    </div>
                    <Badge variant="outline" className={`${getUrgencyColor(selectedResult.urgencyLevel)}`}>
                      {selectedResult.urgencyLevel.charAt(0).toUpperCase() + selectedResult.urgencyLevel.slice(1)}{" "}
                      Urgency
                    </Badge>
                  </div>
                </CardHeader>
                <CardContent className="space-y-6">
                  {/* Symptoms Section */}
                  <div>
                    <h3 className="font-semibold text-foreground mb-3">Reported Symptoms</h3>
                    <div className="flex flex-wrap gap-2">
                      {selectedResult.symptoms.map((symptom, idx) => (
                        <Badge key={idx} variant="secondary">
                          {symptom}
                        </Badge>
                      ))}
                    </div>
                  </div>

                  {/* Divider */}
                  <div className="h-px bg-border" />

                  {/* Recommendation Section */}
                  <div>
                    <h3 className="font-semibold text-foreground mb-3">Medical Recommendation</h3>
                    <div className="bg-card border border-border rounded-lg p-4">
                      <p className="text-sm text-foreground leading-relaxed">{selectedResult.recommendation}</p>
                    </div>
                  </div>

                  {/* Follow-up Section */}
                  {selectedResult.followUpSuggested && (
                    <div className="bg-accent/10 border border-accent/30 rounded-lg p-4">
                      <p className="text-sm font-medium text-accent mb-2">Follow-up Suggested</p>
                      <p className="text-xs text-accent/80">
                        This assessment suggests scheduling a follow-up consultation with a healthcare provider.
                      </p>
                    </div>
                  )}

                  {/* Actions */}
                  <div className="flex gap-3">
                    <Link href="/triage" className="flex-1">
                      <Button className="w-full bg-primary hover:bg-primary/90 text-primary-foreground">
                        Start New Assessment
                      </Button>
                    </Link>
                    <Button variant="outline" className="flex-1 bg-transparent">
                      Print Results
                    </Button>
                  </div>

                  {/* Disclaimer */}
                  <div className="bg-muted/50 rounded-lg p-3">
                    <p className="text-xs text-muted-foreground">
                      This assessment is for informational purposes only and should not replace professional medical
                      advice. Always consult with a qualified healthcare provider for diagnosis and treatment.
                    </p>
                  </div>
                </CardContent>
              </Card>
            )}
          </div>
        </div>
      </main>
    </div>
  )
}
