import { useState } from 'react';
import { Task } from '@/types/task';
import { taskApi } from '@/lib/api';

interface UseCreateTaskReturn {
  createTask: (taskData: any) => Promise<Task | null>;
  loading: boolean;
  error: string | null;
  success: boolean;
}

export const useCreateTask = (): UseCreateTaskReturn => {
  const [loading, setLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<boolean>(false);

  const createTask = async (taskData: any): Promise<Task | null> => {
    setLoading(true);
    setError(null);
    setSuccess(false);

    try {
      const result = await taskApi.createTask(taskData);
      setSuccess(true);
      return result;
    } catch (err) {
      const errorMessage = err instanceof Error ? err.message : 'Failed to create task';
      setError(errorMessage);
      return null;
    } finally {
      setLoading(false);
    }
  };

  return {
    createTask,
    loading,
    error,
    success,
  };
};