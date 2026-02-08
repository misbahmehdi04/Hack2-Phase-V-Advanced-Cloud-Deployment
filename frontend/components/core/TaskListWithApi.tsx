

'use client';

import React, { useState, useMemo, useEffect } from 'react';
import { Task } from '@/types/task';
import { taskApi } from '@/lib/api';
import TaskItem from './TaskItem';
import FilterControls from './FilterControls';
import SortControls from './SortControls';
import { useTaskFilters } from '@/hooks/useTaskFilters';

interface TaskListProps {
  initialTasks: Task[];
  loading?: boolean;
  onTaskUpdate?: (task: Task) => void;
  onTaskDelete?: (taskId: string) => void;
}

const TaskList: React.FC<TaskListProps> = ({
  initialTasks,
  loading = false,
  onTaskUpdate,
  onTaskDelete
}) => {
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
      const updatedTask = await taskApi.updateTask(id, {
        completed: !tasks.find(t => t.id === id)?.completed
      });

      if (onTaskUpdate) {
        onTaskUpdate(updatedTask);
      }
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
      if (onTaskDelete) {
        onTaskDelete(id);
      }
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
        onClick={() => handleDeleteTask(task.id)}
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
              className="p-4 rounded-lg border border-gray-200 bg-gray-50 animate-pulse"
            >
              <div className="flex items-start space-x-3">
                <div className="w-5 h-5 rounded border border-gray-300 bg-gray-200"></div>
                <div className="flex-1 min-w-0">
                  <div className="h-4 bg-gray-200 rounded w-3/4 mb-2"></div>
                  <div className="h-3 bg-gray-200 rounded w-full mb-1"></div>
                  <div className="h-3 bg-gray-200 rounded w-1/2"></div>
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

      <div className="space-y-3">
        {filteredAndSortedTasks.length > 0 ? (
          memoizedTaskItems
        ) : (
          <div className="text-center py-8 text-gray-500">
            {filters.filter.status === 'completed'
              ? 'No completed tasks found'
              : filters.filter.status === 'pending'
              ? 'No pending tasks found'
              : 'No tasks found'}
          </div>
        )}
      </div>
    </div>
  );
};

export default TaskList;