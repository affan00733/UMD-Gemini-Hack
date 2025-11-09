"use client"

import { useState, useEffect } from "react"
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, LineChart, Line } from "recharts"
import { Users, FileText, Activity, AlertCircle, Settings } from "lucide-react"
import Link from "next/link"
import { useAuth } from "@/lib/auth-context"
import { useRouter } from "next/navigation"

interface AnalyticsData {
  date: string
  assessments: number
  users: number
}

interface User {
  id: string
  email: string
  createdAt: string
  assessments: number
  lastActive: string
}

interface Assessment {
  id: string
  userId: string
  userEmail: string
  symptoms: string
  severity: "low" | "moderate" | "high" | "critical"
  date: string
  status: "completed" | "pending"
}

const analyticsData: AnalyticsData[] = [
  { date: "Mon", assessments: 24, users: 8 },
  { date: "Tue", assessments: 31, users: 12 },
  { date: "Wed", assessments: 28, users: 10 },
  { date: "Thu", assessments: 35, users: 15 },
  { date: "Fri", assessments: 42, users: 18 },
  { date: "Sat", assessments: 19, users: 7 },
  { date: "Sun", assessments: 15, users: 5 },
]

const mockUsers: User[] = [
  { id: "1", email: "john@example.com", createdAt: "2024-01-15", assessments: 5, lastActive: "2 hours ago" },
  { id: "2", email: "sarah@example.com", createdAt: "2024-01-20", assessments: 3, lastActive: "1 day ago" },
  { id: "3", email: "mike@example.com", createdAt: "2024-01-22", assessments: 8, lastActive: "30 min ago" },
  { id: "4", email: "emma@example.com", createdAt: "2024-01-25", assessments: 2, lastActive: "3 days ago" },
]

const mockAssessments: Assessment[] = [
  {
    id: "1",
    userId: "1",
    userEmail: "john@example.com",
    symptoms: "Headache, fever",
    severity: "moderate",
    date: "2024-01-28",
    status: "completed",
  },
  {
    id: "2",
    userId: "2",
    userEmail: "sarah@example.com",
    symptoms: "Cough, sore throat",
    severity: "low",
    date: "2024-01-28",
    status: "completed",
  },
  {
    id: "3",
    userId: "3",
    userEmail: "mike@example.com",
    symptoms: "Chest pain",
    severity: "critical",
    date: "2024-01-28",
    status: "pending",
  },
  {
    id: "4",
    userId: "4",
    userEmail: "emma@example.com",
    symptoms: "Dizziness",
    severity: "high",
    date: "2024-01-27",
    status: "completed",
  },
]

export default function AdminPage() {
  const { user } = useAuth()
  const router = useRouter()
  const [activeTab, setActiveTab] = useState("overview")
  const [selectedAssessment, setSelectedAssessment] = useState<Assessment | null>(null)
  const [diag, setDiag] = useState<any>(null)
  const [backend, setBackend] = useState<any>(null)

  useEffect(() => {
    const fetchDiag = async () => {
      try {
        const a = await fetch('/api/admin/health', { cache: 'no-store' })
        const dj = await a.json()
        setDiag(dj)
      } catch {}
      try {
        const b = await fetch((process.env.NEXT_PUBLIC_BACKEND_URL || 'http://127.0.0.1:8000') + '/health', { cache: 'no-store' })
        if (b.ok) setBackend(await b.json())
      } catch {}
    }
    fetchDiag()
  }, [])

  if (!user) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-background">
        <div className="text-center">
          <h1 className="text-2xl font-bold text-foreground mb-4">Access Denied</h1>
          <p className="text-muted-foreground mb-6">You must be logged in to access the admin panel.</p>
          <Link
            href="/auth"
            className="inline-block px-6 py-2 bg-primary text-primary-foreground rounded-lg hover:bg-primary/90"
          >
            Sign In
          </Link>
        </div>
      </div>
    )
  }

  const totalUsers = mockUsers.length
  const totalAssessments = mockAssessments.length
  const criticalAssessments = mockAssessments.filter((a) => a.severity === "critical").length

  const getSeverityColor = (severity: Assessment["severity"]) => {
    switch (severity) {
      case "critical":
        return "bg-red-100 text-red-800"
      case "high":
        return "bg-orange-100 text-orange-800"
      case "moderate":
        return "bg-yellow-100 text-yellow-800"
      case "low":
        return "bg-green-100 text-green-800"
    }
  }

  return (
    <main className="min-h-screen bg-gradient-to-br from-background to-slate-50 py-8">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        {/* Header */}
        <div className="mb-8 flex items-center justify-between">
          <div>
            <h1 className="text-4xl font-bold text-foreground">Admin Dashboard</h1>
            <p className="text-muted-foreground mt-2">System overview and management</p>
          </div>
          <Link href="/profile" className="p-2 hover:bg-slate-100 rounded-lg transition-colors">
            <Settings className="w-6 h-6 text-muted-foreground" />
          </Link>
        </div>

        {/* Quick Stats */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-8">
          {/* Diagnostics */}
          <div className="bg-white rounded-lg border border-border p-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-muted-foreground">Backend Health</p>
                <p className="text-3xl font-bold text-foreground mt-2">{backend?.ok ? 'OK' : 'ERR'}</p>
              </div>
              <Activity className="w-10 h-10 text-primary/20" />
            </div>
            <p className="text-xs text-muted-foreground mt-2 break-all">Model: {process.env.VERTEX_GEMINI_MODEL || 'gemini-2.5-pro'}</p>
            {diag && (
              <p className="text-xs text-muted-foreground mt-2 break-all">Firestore: {diag.firestoreWrite ? 'write-ok' : 'fail'} | Project: {diag.projectId}</p>
            )}
          </div>

          {/* Keep original cards */}
          <div className="bg-white rounded-lg border border-border p-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-muted-foreground">Total Users</p>
                <p className="text-3xl font-bold text-foreground mt-2">{totalUsers}</p>
              </div>
              <Users className="w-10 h-10 text-primary/20" />
            </div>
            <p className="text-sm text-muted-foreground mt-4">Mock metric</p>
          </div>

          <div className="bg-white rounded-lg border border-border p-6">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-sm text-muted-foreground">Critical Cases</p>
                <p className="text-3xl font-bold text-red-600 mt-2">{criticalAssessments}</p>
              </div>
              <AlertCircle className="w-10 h-10 text-red-400/20" />
            </div>
            <p className="text-sm text-muted-foreground mt-4">Mock metric</p>
          </div>
        </div>

        {/* Navigation Tabs */}
        <div className="mb-6 flex gap-4 border-b border-border">
          {["overview", "users", "assessments"].map((tab) => (
            <button
              key={tab}
              onClick={() => {
                setActiveTab(tab)
                setSelectedAssessment(null)
              }}
              className={`px-4 py-3 font-medium border-b-2 transition-colors ${
                activeTab === tab
                  ? "text-primary border-primary"
                  : "text-muted-foreground border-transparent hover:text-foreground"
              }`}
            >
              {tab.charAt(0).toUpperCase() + tab.slice(1)}
            </button>
          ))}
        </div>

        {/* Overview Tab */}
        {activeTab === "overview" && (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Assessment Trend */}
            <div className="bg-white rounded-lg border border-border p-6">
              <h3 className="font-semibold text-foreground mb-4">Assessment Trend</h3>
              <ResponsiveContainer width="100%" height={300}>
                <LineChart data={analyticsData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
                  <XAxis dataKey="date" stroke="#9ca3af" />
                  <YAxis stroke="#9ca3af" />
                  <Tooltip
                    contentStyle={{ backgroundColor: "#1f2937", border: "none", borderRadius: "0.5rem" }}
                    labelStyle={{ color: "#f3f4f6" }}
                  />
                  <Line type="monotone" dataKey="assessments" stroke="#0ea5e9" strokeWidth={2} dot={false} />
                </LineChart>
              </ResponsiveContainer>
            </div>

            {/* User Growth */}
            <div className="bg-white rounded-lg border border-border p-6">
              <h3 className="font-semibold text-foreground mb-4">User Growth</h3>
              <ResponsiveContainer width="100%" height={300}>
                <BarChart data={analyticsData}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
                  <XAxis dataKey="date" stroke="#9ca3af" />
                  <YAxis stroke="#9ca3af" />
                  <Tooltip
                    contentStyle={{ backgroundColor: "#1f2937", border: "none", borderRadius: "0.5rem" }}
                    labelStyle={{ color: "#f3f4f6" }}
                  />
                  <Bar dataKey="users" fill="#14b8a6" radius={[8, 8, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        )}

        {/* Users Tab */}
        {activeTab === "users" && (
          <div className="bg-white rounded-lg border border-border overflow-hidden">
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead className="bg-slate-50 border-b border-border">
                  <tr>
                    <th className="text-left px-6 py-3 font-semibold text-foreground">Email</th>
                    <th className="text-left px-6 py-3 font-semibold text-foreground">Joined</th>
                    <th className="text-left px-6 py-3 font-semibold text-foreground">Assessments</th>
                    <th className="text-left px-6 py-3 font-semibold text-foreground">Last Active</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {mockUsers.map((user) => (
                    <tr key={user.id} className="hover:bg-slate-50 transition-colors">
                      <td className="px-6 py-4 text-foreground">{user.email}</td>
                      <td className="px-6 py-4 text-muted-foreground">{user.createdAt}</td>
                      <td className="px-6 py-4 text-foreground font-medium">{user.assessments}</td>
                      <td className="px-6 py-4 text-muted-foreground">{user.lastActive}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* Assessments Tab */}
        {activeTab === "assessments" && (
          <div className="space-y-4">
            {mockAssessments.map((assessment) => (
              <div
                key={assessment.id}
                onClick={() => setSelectedAssessment(assessment)}
                className="bg-white rounded-lg border border-border p-6 hover:shadow-md transition-shadow cursor-pointer"
              >
                <div className="flex items-start justify-between">
                  <div className="flex-1">
                    <div className="flex items-center gap-3 mb-2">
                      <h4 className="font-semibold text-foreground">{assessment.userEmail}</h4>
                      <span
                        className={`px-2 py-1 text-xs font-medium rounded ${getSeverityColor(assessment.severity)}`}
                      >
                        {assessment.severity.charAt(0).toUpperCase() + assessment.severity.slice(1)}
                      </span>
                    </div>
                    <p className="text-muted-foreground mb-2">Symptoms: {assessment.symptoms}</p>
                    <div className="flex gap-6 text-sm text-muted-foreground">
                      <span>Date: {assessment.date}</span>
                      <span>Status: {assessment.status}</span>
                    </div>
                  </div>
                  <Activity className="w-5 h-5 text-muted-foreground flex-shrink-0" />
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </main>
  )
}
