import { NextRequest } from 'next/server';

// Simple user data (in a real app, this would come from a database)
const users = [
  { id: '1', email: 'user@example.com', password: 'password123', name: 'Test User' },
];

// Helper function to generate a simple JWT-like token (not cryptographically secure for production)
function generateToken(userId: string): string {
  // In a real application, use a proper JWT library like 'jose' or 'jsonwebtoken'
  const payload = {
    userId,
    exp: Math.floor(Date.now() / 1000) + (60 * 60 * 24), // Token expires in 24 hours
  };

  // Base64 encode the payload (not secure, just for demonstration)
  const token = btoa(JSON.stringify(payload));
  return token;
}

// Helper function to verify a token (not cryptographically secure for production)
function verifyToken(token: string): { userId: string } | null {
  try {
    // Decode the token
    const payload = JSON.parse(atob(token));

    // Check if token is expired
    const now = Math.floor(Date.now() / 1000);
    if (payload.exp < now) {
      return null;
    }

    return { userId: payload.userId };
  } catch (error) {
    console.error('Token verification error:', error);
    return null;
  }
}

export async function POST(request: NextRequest) {
  try {
    const { email, password } = await request.json();

    // Validate input
    if (!email || !password) {
      return Response.json(
        { error: 'Email and password are required' },
        { status: 400 }
      );
    }

    // Find user by email
    const user = users.find(u => u.email === email);
    if (!user || user.password !== password) {
      return Response.json(
        { error: 'Invalid email or password' },
        { status: 401 }
      );
    }

    // Generate token
    const token = generateToken(user.id);

    // Return user data and token
    return Response.json({
      user: {
        id: user.id,
        email: user.email,
        name: user.name,
      },
      token,
    });
  } catch (error) {
    console.error('Login error:', error);
    return Response.json(
      { error: 'Internal server error' },
      { status: 500 }
    );
  }
}

// Add a GET endpoint to verify token
export async function GET(request: NextRequest) {
  try {
    // Extract token from Authorization header
    const authHeader = request.headers.get('authorization');
    const token = authHeader?.split(' ')[1] || null;

    if (!token) {
      return Response.json(
        { error: 'Token is required' },
        { status: 401 }
      );
    }

    // Verify token
    const payload = verifyToken(token);
    if (!payload) {
      return Response.json(
        { error: 'Invalid or expired token' },
        { status: 401 }
      );
    }

    // Find user by ID
    const user = users.find(u => u.id === payload.userId);
    if (!user) {
      return Response.json(
        { error: 'User not found' },
        { status: 404 }
      );
    }

    // Return user data
    return Response.json({
      user: {
        id: user.id,
        email: user.email,
        name: user.name,
      },
    });
  } catch (error) {
    console.error('Token verification error:', error);
    return Response.json(
      { error: 'Internal server error' },
      { status: 500 }
    );
  }
}