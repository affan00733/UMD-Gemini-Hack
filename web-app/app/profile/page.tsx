"use client"

import { useAuth } from "@/lib/auth-context"
import { useRouter } from "next/navigation"
import { useEffect, useState } from "react"
import Link from "next/link"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Badge } from "@/components/ui/badge"
import { signOut } from "firebase/auth"
import { auth } from "@/lib/firebase"
import { saveProfile as saveProfileApi } from "@/lib/api"

export default function ProfilePage() {
  const { user, loading } = useAuth()
  const router = useRouter()
  const [isSaving, setIsSaving] = useState(false)
  const [activeTab, setActiveTab] = useState<"medical" | "account">("medical")
  const [profileData, setProfileData] = useState({
    firstName: "",
    lastName: "",
    dateOfBirth: "",
    bloodType: "",
    allergies: "",
    medications: "",
    medicalConditions: "",
  })
  const [initialData, setInitialData] = useState(profileData)
  const [saveMsg, setSaveMsg] = useState<string | null>(null)

  useEffect(() => {
    if (!loading && !user) {
      router.push("/auth")
    }
  }, [user, loading, router])

  useEffect(() => {
    // Simulate loading user profile data
    if (user?.email) {
      const mockData = {
        firstName: "John",
        lastName: "Doe",
        dateOfBirth: "1990-05-15",
        bloodType: "O+",
        allergies: "Penicillin",
        medications: "None",
        medicalConditions: "None",
      }
      setProfileData(mockData)
      setInitialData(mockData)
    }
  }, [user])

  const handleInputChange = (field: string, value: string) => {
    setProfileData((prev) => ({
      ...prev,
      [field]: value,
    }))
  }

  function ageFromDob(dateStr: string): number | undefined {
    if (!dateStr) return undefined
    const dob = new Date(dateStr)
    if (isNaN(dob.getTime())) return undefined
    const diff = Date.now() - dob.getTime()
    const ageDt = new Date(diff)
    return Math.abs(ageDt.getUTCFullYear() - 1970)
  }

  const handleSaveProfile = async () => {
    setIsSaving(true)
    setSaveMsg(null)
    try {
      const age = ageFromDob(profileData.dateOfBirth)
      const allergies = profileData.allergies
        .split(",")
        .map((s) => s.trim())
        .filter(Boolean)
        .map((name) => ({ name }))
      const meds = profileData.medications
        .split(",")
        .map((s) => s.trim())
        .filter(Boolean)
        .map((name) => ({ name }))
      const conditions = profileData.medicalConditions
        .split(",")
        .map((s) => s.trim())
        .filter(Boolean)
        .map((name) => ({ name }))
      await saveProfileApi({
        age,
        sex: "unknown",
        pregnancy_status: "unknown",
        conditions,
        meds,
        allergies,
      })
      setInitialData(profileData)
      setSaveMsg("Saved to backend.")
    } catch (error) {
      console.error("Error saving profile:", error)
      setSaveMsg("Failed to save profile. Is the backend running on http://localhost:8000?")
    } finally {
      setIsSaving(false)
    }
  }

  const handleSignOut = async () => {
    try {
      await signOut(auth)
      router.push("/")
    } catch (error) {
      console.error("Error signing out:", error)
    }
  }

  const isChanged = JSON.stringify(profileData) !== JSON.stringify(initialData)

  if (loading) {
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

      <main className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
        <div className="mb-8">
          <h2 className="text-3xl font-bold text-foreground mb-2">Profile Settings</h2>
          <p className="text-muted-foreground">Manage your medical information and account settings</p>
        </div>

        {/* Tabs */}
        <div className="flex gap-4 mb-6 border-b border-border">
          <button
            onClick={() => setActiveTab("medical")}
            className={`px-4 py-2 font-medium transition-colors ${
              activeTab === "medical"
                ? "text-primary border-b-2 border-primary"
                : "text-muted-foreground hover:text-foreground"
            }`}
          >
            Medical Information
          </button>
          <button
            onClick={() => setActiveTab("account")}
            className={`px-4 py-2 font-medium transition-colors ${
              activeTab === "account"
                ? "text-primary border-b-2 border-primary"
                : "text-muted-foreground hover:text-foreground"
            }`}
          >
            Account Settings
          </button>
        </div>

        {/* Medical Information Tab */}
        {activeTab === "medical" && (
          <Card>
            <CardHeader>
              <CardTitle>Medical Information</CardTitle>
              <CardDescription>Keep your medical history up to date for better health guidance</CardDescription>
            </CardHeader>
            <CardContent className="space-y-6">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <div>
                  <label className="text-sm font-medium text-foreground">First Name</label>
                  <Input
                    value={profileData.firstName}
                    onChange={(e) => handleInputChange("firstName", e.target.value)}
                    placeholder="John"
                    className="mt-1"
                  />
                </div>
                <div>
                  <label className="text-sm font-medium text-foreground">Last Name</label>
                  <Input
                    value={profileData.lastName}
                    onChange={(e) => handleInputChange("lastName", e.target.value)}
                    placeholder="Doe"
                    className="mt-1"
                  />
                </div>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <div>
                  <label className="text-sm font-medium text-foreground">Date of Birth</label>
                  <Input
                    type="date"
                    value={profileData.dateOfBirth}
                    onChange={(e) => handleInputChange("dateOfBirth", e.target.value)}
                    className="mt-1"
                  />
                </div>
                <div>
                  <label className="text-sm font-medium text-foreground">Blood Type</label>
                  <Input
                    value={profileData.bloodType}
                    onChange={(e) => handleInputChange("bloodType", e.target.value)}
                    placeholder="O+"
                    className="mt-1"
                  />
                </div>
              </div>

              <div>
                <label className="text-sm font-medium text-foreground">Allergies</label>
                <Input
                  value={profileData.allergies}
                  onChange={(e) => handleInputChange("allergies", e.target.value)}
                  placeholder="e.g., Penicillin, Nuts"
                  className="mt-1"
                />
              </div>

              <div>
                <label className="text-sm font-medium text-foreground">Current Medications</label>
                <Input
                  value={profileData.medications}
                  onChange={(e) => handleInputChange("medications", e.target.value)}
                  placeholder="e.g., Aspirin 100mg daily"
                  className="mt-1"
                />
              </div>

              <div>
                <label className="text-sm font-medium text-foreground">Medical Conditions</label>
                <Input
                  value={profileData.medicalConditions}
                  onChange={(e) => handleInputChange("medicalConditions", e.target.value)}
                  placeholder="e.g., Diabetes, Hypertension"
                  className="mt-1"
                />
              </div>

              <div className="bg-blue-50 dark:bg-blue-950 border border-blue-200 dark:border-blue-800 rounded-lg p-4">
                <p className="text-sm text-blue-900 dark:text-blue-100">
                  This information helps us provide more personalized health assessments and recommendations.
                </p>
              </div>

              <div className="flex gap-3">
                <Button
                  onClick={handleSaveProfile}
                  disabled={!isChanged || isSaving}
                  className="bg-primary hover:bg-primary/90 text-primary-foreground"
                >
                  {isSaving ? "Saving..." : "Save Changes"}
                </Button>
                {isChanged && (
                  <Button variant="outline" onClick={() => setProfileData(initialData)}>
                    Discard Changes
                  </Button>
                )}
              </div>

              {saveMsg && (
                <div className={`mt-4 text-sm ${saveMsg.startsWith("Failed") ? "text-destructive" : "text-muted-foreground"}`}>
                  {saveMsg}
                </div>
              )}
            </CardContent>
          </Card>
        )}

        {/* Account Settings Tab */}
        {activeTab === "account" && (
          <div className="space-y-6">
            {/* Email Section */}
            <Card>
              <CardHeader>
                <CardTitle>Email Address</CardTitle>
                <CardDescription>Your account email</CardDescription>
              </CardHeader>
              <CardContent>
                <div className="flex items-center justify-between p-4 bg-muted rounded-lg">
                  <div>
                    <p className="font-medium text-foreground">{user.email}</p>
                    <p className="text-sm text-muted-foreground">
                      {user.emailVerified ? "Verified" : "Pending verification"}
                    </p>
                  </div>
                  <Badge variant={user.emailVerified ? "default" : "secondary"}>
                    {user.emailVerified ? "Verified" : "Unverified"}
                  </Badge>
                </div>
              </CardContent>
            </Card>

            {/* Account Information */}
            <Card>
              <CardHeader>
                <CardTitle>Account Information</CardTitle>
                <CardDescription>Your Sanare account details</CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                  <div>
                    <p className="text-sm font-medium text-muted-foreground">User ID</p>
                    <p className="text-sm font-mono text-foreground mt-1">{user.uid.substring(0, 20)}...</p>
                  </div>
                  <div>
                    <p className="text-sm font-medium text-muted-foreground">Account Created</p>
                    <p className="text-sm text-foreground mt-1">
                      {user.metadata?.creationTime ? new Date(user.metadata.creationTime).toLocaleDateString() : "N/A"}
                    </p>
                  </div>
                </div>
              </CardContent>
            </Card>

            {/* Sign Out Section */}
            <Card className="border-destructive/50">
              <CardHeader>
                <CardTitle className="text-destructive">Sign Out</CardTitle>
                <CardDescription>Sign out of your Sanare account</CardDescription>
              </CardHeader>
              <CardContent>
                <Button
                  onClick={handleSignOut}
                  variant="destructive"
                  className="bg-destructive hover:bg-destructive/90"
                >
                  Sign Out
                </Button>
              </CardContent>
            </Card>
          </div>
        )}
      </main>
    </div>
  )
}
