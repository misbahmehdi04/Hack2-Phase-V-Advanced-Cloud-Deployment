'use client';

import React, { useEffect, useState } from 'react';
import { useAuth } from '../context/AuthContext'; // Import the main app's auth context
import ChatInterface from '../components/chatbot/ChatInterface'; // Updated import path
import { useRouter } from 'next/navigation';

const ChatPage: React.FC = () => {
  const router = useRouter();
  const { user, token, isAuthenticated, loading } = useAuth(); // Use the main app's auth context
  const [userId, setUserId] = useState<string | null>(null);

  useEffect(() => {
    if (loading) return; // Wait for auth loading to complete

    if (!isAuthenticated) {
      // Redirect to login if not authenticated
      router.push('/login');
      return;
    }

    if (user) {
      setUserId(user.id);
    } else {
      // Fallback if user object is not available
      setUserId('demo-user-' + Date.now());
    }
  }, [isAuthenticated, loading, user, router]);

  if (loading) {
    return <div className="flex items-center justify-center min-h-screen">Loading...</div>;
  }

  if (!isAuthenticated || !userId) {
    return <div className="flex items-center justify-center min-h-screen">Please authenticate to access the chat.</div>;
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-[#0B1020] via-[#0F172A] to-[#020617] py-8">
      <div className="max-w-4xl mx-auto px-4 sm:px-6">
        <div className="bg-slate-900/80 backdrop-blur-sm rounded-2xl shadow-2xl p-6 sm:p-8 border border-slate-700/50">
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between mb-8">
            <div className="flex items-center gap-3 mb-4 sm:mb-0">
              <div className="bg-gradient-to-r from-blue-500 to-purple-600 p-2 rounded-lg">
                <svg xmlns="http://www.w3.org/2000/svg" className="h-6 w-6 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 10h.01M12 10h.01M16 10h.01M9 16H5a2 2 0 01-2-2V6a2 2 0 012-2h14a2 2 0 012 2v8a2 2 0 01-2 2h-5l-5 5v-5z" />
                </svg>
              </div>
              <h1 className="text-2xl sm:text-3xl font-bold text-slate-100">Todo AI Chatbot</h1>
            </div>
            <a href="/tasks" className="text-slate-300 hover:text-slate-100 flex items-center gap-1 px-3 py-2 rounded-lg hover:bg-slate-800/50 transition-colors">
              <svg xmlns="http://www.w3.org/2000/svg" className="h-5 w-5" viewBox="0 0 20 20" fill="currentColor">
                <path fillRule="evenodd" d="M9.707 16.707a1 1 0 01-1.414 0l-6-6a1 1 0 010-1.414l6-6a1 1 0 011.414 1.414L5.414 9H17a1 1 0 110 2H5.414l4.293 4.293a1 1 0 010 1.414z" clipRule="evenodd" />
              </svg>
              Back to Tasks
            </a>
          </div>
          <div className="mt-4">
            <ChatInterface
              userId={userId}
              onTaskMutation={() => {
                // The task mutation has occurred, we could potentially
                // dispatch an event or update a global state to notify
                // the tasks page to refresh, but for simplicity we'll
                // just log that a task mutation occurred
                console.log('Task mutation occurred via chatbot');
              }}
            />
          </div>
        </div>
      </div>
    </div>
  );
};

export default ChatPage;