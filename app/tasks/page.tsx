'use client';

import React, { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import { useAuth } from '../context/AuthContext';
import { api } from '../lib/api';
import { Task } from '../../types/task';
import TaskList from '../../frontend/components/core/TaskList';
import CreateTaskForm from '../../frontend/components/core/CreateTaskForm';

// Client component to fetch tasks and render the task list page
const TasksPage = () => {
  const [tasks, setTasks] = useState<Task[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const { isAuthenticated, loading: authLoading, logout, user } = useAuth();
  const router = useRouter();

  // Redirect if not authenticated (after auth state is loaded)
  useEffect(() => {
    if (!authLoading && !isAuthenticated) {
      router.push('/login');
    }
  }, [isAuthenticated, authLoading, router]);

  // Fetch tasks when component mounts (if authenticated)
  useEffect(() => {
    if (!isAuthenticated || authLoading) return;

    const fetchTasks = async () => {
      try {
        setLoading(true);
        setError(null);

        const tasksData: Task[] = await api.tasks.list();
        setTasks(tasksData);
      } catch (err) {
        console.error('Error fetching tasks:', err);
        const errorMessage = err instanceof Error ? err.message : 'Failed to fetch tasks';

        // If session expired, logout and redirect
        if (errorMessage.includes('expired') || errorMessage.includes('Session')) {
          logout();
          router.push('/login');
          return;
        }

        setError(errorMessage);
      } finally {
        setLoading(false);
      }
    };

    fetchTasks();
  }, [isAuthenticated, authLoading, router, logout]);

  const handleLogout = () => {
    logout();
    router.push('/login');
  };

  // Handle task creation
  const handleTaskCreated = (newTask: Task) => {
    setTasks(prevTasks => [newTask, ...prevTasks]);
  };

  // Handle task update
  const handleTaskUpdated = (updatedTask: Task) => {
    setTasks(prevTasks =>
      prevTasks.map(task =>
        task.id === updatedTask.id ? updatedTask : task
      )
    );
  };

  // Handle task deletion
  const handleTaskDeleted = (taskId: string) => {
    setTasks(prevTasks =>
      prevTasks.filter(task => task.id !== taskId)
    );
  };

  // Show loading state while checking auth
  if (authLoading) {
    return (
      <div className="min-h-screen bg-gradient-to-br from-[#0B1020] via-[#0F172A] to-[#020617] py-8">
        <div className="max-w-4xl mx-auto px-4">
          <div className="flex justify-center items-center h-64">
            <div className="animate-spin rounded-full h-12 w-12 border-t-2 border-b-2 border-indigo-500"></div>
          </div>
        </div>
      </div>
    );
  }

  // Don't render if not authenticated (will redirect)
  if (!isAuthenticated) {
    return null;
  }

  return (
    <div className="min-h-screen bg-gradient-to-br from-[#0B1020] via-[#0F172A] to-[#020617] py-8">
      <div className="max-w-4xl mx-auto px-4 sm:px-6">
        <div className="bg-slate-900/80 backdrop-blur-sm rounded-2xl shadow-2xl p-6 sm:p-8 border border-slate-700/50">
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between mb-8">
            <div>
              <h1 className="text-2xl sm:text-3xl font-bold italic text-slate-100">Task List</h1>
              <p className="text-slate-400 mt-1 italic">Manage your tasks efficiently</p>
            </div>
            <div className="mt-4 sm:mt-0 flex items-center gap-4">
              <div className="inline-flex items-center px-3 py-1 rounded-full text-sm font-bold italic bg-indigo-500/20 text-indigo-300 border border-indigo-500/30">
                <svg className="w-4 h-4 mr-1" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M9 5H7a2 2 0 00-2 2v10a2 2 0 002 2h8a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2" />
                </svg>
                {tasks.length} {tasks.length === 1 ? 'task' : 'tasks'}
              </div>
              {/* User info and logout */}
              {user && (
                <div className="flex items-center gap-2">
                  <span className="text-sm text-slate-400 hidden sm:inline">{user.email}</span>
                  <button
                    onClick={handleLogout}
                    className="text-sm text-slate-500 hover:text-slate-300 px-2 py-1 rounded hover:bg-slate-800 transition-colors"
                  >
                    <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a3 3 0 01-3 3H6a3 3 0 01-3-3V7a3 3 0 013-3h4a3 3 0 013 3v1" />
                    </svg>
                  </button>
                </div>
              )}
            </div>
          </div>

          {/* Create Task Form */}
          <div className="mb-8">
            <CreateTaskForm onTaskCreated={handleTaskCreated} />
          </div>

          {error ? (
            <div className="bg-red-900/20 border border-red-800/50 text-red-400 px-4 py-4 rounded-lg mb-6 flex items-start">
              <svg className="w-5 h-5 mr-2 mt-0.5 flex-shrink-0" fill="currentColor" viewBox="0 0 20 20">
                <path fillRule="evenodd" d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7 4a1 1 0 11-2 0 1 1 0 012 0zm-1-9a1 1 0 00-1 1v4a1 1 0 102 0V6a1 1 0 00-1-1z" clipRule="evenodd" />
              </svg>
              <div>
                <p className="font-bold italic text-red-300">Error loading tasks</p>
                <p className="text-sm mt-1 italic">{error}</p>
                <p className="text-sm mt-2 italic">Please try again later.</p>
              </div>
            </div>
          ) : (
            <TaskList initialTasks={tasks} loading={loading} />
          )}
        </div>
      </div>
    </div>
  );
};

export default TasksPage;