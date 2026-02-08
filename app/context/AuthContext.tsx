'use client';

import React, { createContext, useContext, useState, useEffect, ReactNode } from 'react';
import { useRouter } from 'next/navigation';

// API configuration - points to FastAPI backend
const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

interface User {
  id: string;
  email: string;
  name: string;
}

interface AuthResponse {
  user: User;
  token: string;
}

interface AuthContextType {
  user: User | null;
  token: string | null;
  login: (email: string, password: string) => Promise<void>;
  logout: () => void;
  isAuthenticated: boolean;
  loading: boolean;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export const AuthProvider = ({ children }: { children: ReactNode }) => {
  const [user, setUser] = useState<User | null>(null);
  const [token, setToken] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const router = useRouter();

  useEffect(() => {
    // Check for token in localStorage on initial load
    const storedToken = localStorage.getItem('auth-token');
    if (storedToken) {
      setToken(storedToken);
      // Validate token and get user info
      validateTokenAndFetchUser(storedToken);
    }
    setLoading(false);
  }, []);

  // Validate token with backend and fetch user info
  const validateTokenAndFetchUser = async (authToken: string) => {
    try {
      const response = await fetch(`${API_BASE_URL}/api/auth/me`, {
        headers: {
          'Authorization': `Bearer ${authToken}`,
          'Content-Type': 'application/json',
        },
      });

      if (response.ok) {
        const data = await response.json();
        setUser(data.user);
      } else {
        // Token is invalid, clear it
        localStorage.removeItem('auth-token');
        setToken(null);
      }
    } catch (error) {
      console.error('Error validating token:', error);
      // On network error, keep the token for now
      // Decode token payload for basic user info
      try {
        const payload = JSON.parse(atob(authToken.split('.')[1]));
        setUser({
          id: payload.sub || payload.userId || '1',
          email: payload.email || 'user@example.com',
          name: payload.name || 'User',
        });
      } catch (decodeError) {
        localStorage.removeItem('auth-token');
        setToken(null);
      }
    }
  };

  const login = async (email: string, password: string) => {
    const url = `${API_BASE_URL}/api/auth/login`;
    console.log('Login request URL:', url);

    try {
      const response = await fetch(url, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({ email, password }),
      });

      console.log('Login response status:', response.status);

      // Handle network errors
      if (!response.ok) {
        const data = await response.json().catch(() => ({}));
        throw new Error(data.detail || data.error || `Login failed: ${response.status} ${response.statusText}`);
      }

      const data = await response.json();
      console.log('Login response data keys:', Object.keys(data));

      if (!data.token) {
        throw new Error('No token received from server');
      }

      // Store token in localStorage
      localStorage.setItem('auth-token', data.token);
      setToken(data.token);

      // Set user data from response
      setUser({
        id: data.id || data.user?.id || '1',
        email: data.email || data.user?.email || email,
        name: data.name || data.user?.name || 'User',
      });

      // Redirect to tasks page
      router.push('/tasks');
    } catch (error) {
      console.error('Login error:', error);
      if (error instanceof TypeError && error.message.includes('fetch')) {
        throw new Error(`Network error: Unable to connect to ${url}. Is the backend running?`);
      }
      throw error;
    }
  };

  const logout = () => {
    localStorage.removeItem('auth-token');
    setToken(null);
    setUser(null);
    router.push('/login');
  };

  const isAuthenticated = !!token;

  const value = {
    user,
    token,
    login,
    logout,
    isAuthenticated,
    loading,
  };

  // Don't render children until we've checked for existing auth
  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="animate-spin rounded-full h-12 w-12 border-t-2 border-b-2 border-blue-500"></div>
      </div>
    );
  }

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
};

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (context === undefined) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};