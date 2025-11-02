"use client"

import type React from "react"

import { useState } from "react"
import { ArrowRight, BookOpen, Heart, Zap, Shield } from "lucide-react"
import Link from "next/link"

interface Article {
  id: string
  title: string
  description: string
  category: "symptom" | "prevention" | "lifestyle" | "emergency"
  readTime: number
  icon: React.ReactNode
}

const articles: Article[] = [
  {
    id: "1",
    title: "Understanding Fever: When to Seek Care",
    description: "Learn about fever symptoms, what they mean, and when it's time to contact a healthcare provider.",
    category: "symptom",
    readTime: 5,
    icon: <Zap className="w-5 h-5" />,
  },
  {
    id: "2",
    title: "Preventive Care: Building Healthy Habits",
    description: "Discover evidence-based strategies for maintaining long-term health and preventing common illnesses.",
    category: "prevention",
    readTime: 7,
    icon: <Heart className="w-5 h-5" />,
  },
  {
    id: "3",
    title: "Sleep and Your Health",
    description: "Understand the crucial role sleep plays in your immune system and overall wellness.",
    category: "lifestyle",
    readTime: 6,
    icon: <BookOpen className="w-5 h-5" />,
  },
  {
    id: "4",
    title: "Emergency Warning Signs",
    description: "Know the critical symptoms that require immediate medical attention and emergency services.",
    category: "emergency",
    readTime: 4,
    icon: <Shield className="w-5 h-5" />,
  },
  {
    id: "5",
    title: "Managing Stress for Better Health",
    description: "Learn practical techniques for stress management and their positive impact on your physical health.",
    category: "lifestyle",
    readTime: 8,
    icon: <Heart className="w-5 h-5" />,
  },
  {
    id: "6",
    title: "Nutrition Basics for Wellness",
    description: "Get guidance on balanced nutrition and dietary choices that support your health goals.",
    category: "prevention",
    readTime: 9,
    icon: <BookOpen className="w-5 h-5" />,
  },
]

const categoryColors: Record<string, { bg: string; text: string; border: string }> = {
  symptom: { bg: "bg-orange-50", text: "text-orange-700", border: "border-orange-200" },
  prevention: { bg: "bg-teal-50", text: "text-teal-700", border: "border-teal-200" },
  lifestyle: { bg: "bg-blue-50", text: "text-blue-700", border: "border-blue-200" },
  emergency: { bg: "bg-red-50", text: "text-red-700", border: "border-red-200" },
}

const categoryLabels: Record<string, string> = {
  symptom: "Symptom Guide",
  prevention: "Prevention",
  lifestyle: "Lifestyle",
  emergency: "Emergency",
}

export default function ResourcesPage() {
  const [selectedCategory, setSelectedCategory] = useState<string | null>(null)

  const filteredArticles = selectedCategory
    ? articles.filter((article) => article.category === selectedCategory)
    : articles

  return (
    <main className="min-h-screen bg-gradient-to-br from-background to-slate-50 py-12">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        {/* Header */}
        <div className="mb-12">
          <h1 className="text-4xl font-bold text-foreground mb-4">Health Resources & Guidance</h1>
          <p className="text-lg text-muted-foreground max-w-2xl">
            Explore evidence-based articles and guidance to help you understand your health, make informed decisions,
            and take preventive action.
          </p>
        </div>

        {/* Category Filter */}
        <div className="mb-8 flex flex-wrap gap-3">
          <button
            onClick={() => setSelectedCategory(null)}
            className={`px-4 py-2 rounded-lg font-medium transition-colors ${
              selectedCategory === null
                ? "bg-primary text-primary-foreground"
                : "bg-white border border-border text-foreground hover:bg-slate-50"
            }`}
          >
            All Resources
          </button>
          {Object.entries(categoryLabels).map(([key, label]) => (
            <button
              key={key}
              onClick={() => setSelectedCategory(key)}
              className={`px-4 py-2 rounded-lg font-medium transition-colors ${
                selectedCategory === key
                  ? "bg-primary text-primary-foreground"
                  : "bg-white border border-border text-foreground hover:bg-slate-50"
              }`}
            >
              {label}
            </button>
          ))}
        </div>

        {/* Articles Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {filteredArticles.map((article) => {
            const colors = categoryColors[article.category]
            return (
              <article
                key={article.id}
                className={`rounded-lg border ${colors.border} ${colors.bg} p-6 hover:shadow-md transition-shadow cursor-pointer group`}
              >
                <div className="flex items-start justify-between mb-4">
                  <div className={`p-2 rounded-lg bg-white/50 ${colors.text}`}>{article.icon}</div>
                  <span className={`text-sm font-medium px-2 py-1 rounded bg-white/60 ${colors.text}`}>
                    {article.readTime} min
                  </span>
                </div>
                <h3 className="text-lg font-semibold text-foreground mb-2 group-hover:text-primary transition-colors">
                  {article.title}
                </h3>
                <p className="text-sm text-muted-foreground mb-4">{article.description}</p>
                <div className="flex items-center text-primary font-medium text-sm group-hover:translate-x-1 transition-transform">
                  Read Article
                  <ArrowRight className="w-4 h-4 ml-2" />
                </div>
              </article>
            )
          })}
        </div>

        {/* Emergency Info Box */}
        <div className="mt-16 p-8 bg-red-50 border-2 border-red-200 rounded-lg">
          <div className="flex items-start gap-4">
            <Shield className="w-6 h-6 text-red-600 flex-shrink-0 mt-1" />
            <div>
              <h3 className="text-lg font-semibold text-red-900 mb-2">Seek Immediate Care If:</h3>
              <ul className="text-red-800 space-y-1 text-sm">
                <li>• You experience severe chest pain or shortness of breath</li>
                <li>• You have signs of stroke (facial drooping, arm weakness, speech difficulty)</li>
                <li>• You have severe bleeding or injuries</li>
                <li>• You experience severe allergic reactions</li>
                <li>• You have signs of poisoning or overdose</li>
              </ul>
              <p className="text-red-900 font-medium mt-4">
                Call emergency services (911) immediately in these situations.
              </p>
            </div>
          </div>
        </div>

        {/* Navigation Links */}
        <div className="mt-12 grid grid-cols-1 md:grid-cols-2 gap-6">
          <Link
            href="/triage"
            className="p-6 bg-primary/10 border border-primary/20 rounded-lg hover:bg-primary/15 transition-colors group"
          >
            <h4 className="font-semibold text-foreground mb-2 group-hover:text-primary transition-colors">
              Start a Symptom Assessment
            </h4>
            <p className="text-sm text-muted-foreground">
              Need help understanding your symptoms? Start our guided triage assessment.
            </p>
          </Link>
          <Link
            href="/profile"
            className="p-6 bg-teal-50 border border-teal-200 rounded-lg hover:bg-teal-100 transition-colors group"
          >
            <h4 className="font-semibold text-foreground mb-2 group-hover:text-teal-700 transition-colors">
              Update Your Health Profile
            </h4>
            <p className="text-sm text-muted-foreground">
              Keep your medical information current for more personalized guidance.
            </p>
          </Link>
        </div>
      </div>
    </main>
  )
}
