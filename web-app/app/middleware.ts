import { type NextRequest, NextResponse } from "next/server"

const publicRoutes = ["/", "/auth"]
const protectedRoutes = ["/dashboard", "/triage", "/results", "/profile", "/admin"]

export function middleware(request: NextRequest) {
  const pathname = request.nextUrl.pathname

  // Check if route is public
  if (publicRoutes.includes(pathname)) {
    return NextResponse.next()
  }

  // For protected routes, we rely on client-side checks with AuthProvider
  // This middleware serves as a base structure for future auth checks
  return NextResponse.next()
}

export const config = {
  matcher: ["/((?!_next|.*\\..*|public).*)"],
}
