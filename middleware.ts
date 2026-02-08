import { NextRequest, NextResponse } from 'next/server';

// Define protected routes
const protectedRoutes = ['/tasks'];

export function middleware(request: NextRequest) {
  // Check if the route is protected
  const isProtectedRoute = protectedRoutes.some(route =>
    request.nextUrl.pathname.startsWith(route)
  );

  if (isProtectedRoute) {
    // Check for auth token in cookies
    const token = request.cookies.get('auth-token')?.value;

    if (!token) {
      // Allow the request to continue - localStorage auth is handled by the client
      // The client-side AuthContext will handle the redirect if needed
      return NextResponse.next();
    }
  }

  // Allow the request to continue
  return NextResponse.next();
}

// Specify which paths the middleware should run on
export const config = {
  matcher: ['/tasks/:path*'],
};