'use client';

import React, { useState, useMemo, memo, useEffect } from 'react';
import { Task } from '@/types/task';
import { taskApi } from '@/lib/api';
import TaskItem from './TaskItem';
import FilterControls from './FilterControls';
import SortControls from './SortControls';
import { useTaskFilters } from '@/hooks/useTaskFilters';

interface TaskListProps {
  initialTasks: Task[];
  loading?: boolean;
}

const TaskList: React.FC<TaskListProps> = ({ initialTasks, loading = false }) => {
  const [tasks, setTasks] = useState<Task[]>(initialTasks);
  const [updatingTaskId, setUpdatingTaskId] = useState<string | null>(null);
  const { filters, updateFilterStatus, updateSortField, applyFilters } = useTaskFilters();

  // Update tasks when initialTasks prop changes
  useEffect(() => {
    setTasks(initialTasks);
  }, [initialTasks]);

  // Apply filters and sorting when they change
  const filteredAndSortedTasks = useMemo(() => applyFilters(tasks), [tasks, applyFilters]);

  // Handle task completion toggle with API call
  const handleToggleComplete = async (id: string) => {
    setUpdatingTaskId(id);

    try {
      // Optimistically update the UI
      setTasks(prevTasks =>
        prevTasks.map(task =>
          task.id === id ? { ...task, completed: !task.completed } : task
        )
      );

      // Update the task in the backend
      await taskApi.updateTask(id, {
        completed: !tasks.find(t => t.id === id)?.completed
      });
    } catch (error) {
      console.error('Failed to update task:', error);
      // Revert the optimistic update on error
      setTasks(prevTasks =>
        prevTasks.map(task =>
          task.id === id ? { ...task, completed: !task.completed } : task
        )
      );
    } finally {
      setUpdatingTaskId(null);
    }
  };

  // Handle task deletion with API call
  const handleDeleteTask = async (id: string) => {
    try {
      await taskApi.deleteTask(id);
      setTasks(prevTasks => prevTasks.filter(task => task.id !== id));
    } catch (error) {
      console.error('Failed to delete task:', error);
    }
  };

  // Memoized TaskItem components to improve rendering performance
  const memoizedTaskItems = useMemo(() => {
    return filteredAndSortedTasks.map((task) => (
      <TaskItem
        key={task.id}
        task={task}
        onToggleComplete={handleToggleComplete}
        onDelete={handleDeleteTask}
      />
    ));
  }, [filteredAndSortedTasks, handleToggleComplete, handleDeleteTask]);

  // Show loading state if loading prop is true
  if (loading) {
    return (
      <div className="w-full">
        <div className="mb-6">
          <FilterControls
            statusFilter={filters.filter.status}
            onStatusChange={updateFilterStatus}
          />
        </div>

        <div className="mb-6">
          <SortControls
            sortField={filters.sort.field}
            sortDirection={filters.sort.direction}
            onSortChange={updateSortField}
          />
        </div>

        <div className="space-y-3">
          {/* Loading skeleton */}
          {[...Array(3)].map((_, index) => (
            <div
              key={index}
              className="p-4 rounded-lg border border-slate-700 bg-slate-900/50 animate-pulse"
            >
              <div className="flex items-start space-x-3">
                <div className="w-5 h-5 rounded border border-slate-600 bg-slate-800"></div>
                <div className="flex-1 min-w-0">
                  <div className="h-4 bg-slate-800 rounded w-3/4 mb-2"></div>
                  <div className="h-3 bg-slate-800 rounded w-full mb-1"></div>
                  <div className="h-3 bg-slate-800 rounded w-1/2"></div>
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>
    );
  }

  return (
    <div className="w-full">
      <div className="mb-6">
        <FilterControls
          statusFilter={filters.filter.status}
          onStatusChange={updateFilterStatus}
        />
      </div>

      <div className="mb-6">
        <SortControls
          sortField={filters.sort.field}
          sortDirection={filters.sort.direction}
          onSortChange={updateSortField}
        />
      </div>

      <div className="space-y-4">
        {filteredAndSortedTasks.length > 0 ? (
          <div className="space-y-4">
            {memoizedTaskItems}
          </div>
        ) : (
          <div className="text-center py-12">
            <div className="mx-auto w-24 h-24 bg-slate-900 rounded-full flex items-center justify-center mb-4 border border-slate-700">
              <svg className="w-12 h-12 text-slate-500" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="1.5" d="M9 5H7a2 2 0 00-2 2v10a2 2 0 002 2h8a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2" />
              </svg>
            </div>
            <h3 className="text-lg font-medium text-slate-200 mb-2">
              {filters.filter.status === 'completed'
                ? 'No completed tasks yet'
                : filters.filter.status === 'pending'
                ? 'No pending tasks'
                : 'No tasks found'}
            </h3>
            <p className="text-slate-500 max-w-md mx-auto">
              {filters.filter.status === 'completed'
                ? 'Complete some tasks to see them here.'
                : filters.filter.status === 'pending'
                ? 'All tasks are completed! Create a new task.'
                : 'Get started by creating your first task.'}
            </p>
          </div>
        )}
      </div>
    </div>
  );
};

export default memo(TaskList);