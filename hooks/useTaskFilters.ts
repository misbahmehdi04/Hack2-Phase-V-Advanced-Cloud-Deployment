'use client';

import { useState, useCallback } from 'react';
import { TaskFilters, FilterState, SortState } from '@/types/task';

// Default filter state
const DEFAULT_FILTER_STATE: FilterState = {
  status: 'all',
};

// Default sort state
const DEFAULT_SORT_STATE: SortState = {
  field: 'createdAt',
  direction: 'desc',
};

// Custom hook for managing task filters and sorting
export const useTaskFilters = () => {
  const [filters, setFilters] = useState<TaskFilters>({
    filter: DEFAULT_FILTER_STATE,
    sort: DEFAULT_SORT_STATE,
  });

  // Update filter status
  const updateFilterStatus = useCallback((status: FilterState['status']) => {
    setFilters(prev => ({
      ...prev,
      filter: { ...prev.filter, status },
    }));
  }, []);

  // Update sort field
  const updateSortField = useCallback((field: SortState['field']) => {
    setFilters(prev => ({
      ...prev,
      sort: {
        ...prev.sort,
        field,
        // When changing sort field, default to ascending unless it's the same field
        direction: prev.sort.field === field ? (prev.sort.direction === 'asc' ? 'desc' : 'asc') : 'asc'
      },
    }));
  }, []);

  // Reset filters to default
  const resetFilters = useCallback(() => {
    setFilters({
      filter: DEFAULT_FILTER_STATE,
      sort: DEFAULT_SORT_STATE,
    });
  }, []);

  // Apply filters to task list
  const applyFilters = useCallback((tasks: any[]) => {
    let filteredTasks = [...tasks];

    // Apply status filter
    if (filters.filter.status !== 'all') {
      filteredTasks = filteredTasks.filter(task => {
        if (filters.filter.status === 'completed') {
          return task.completed;
        } else if (filters.filter.status === 'pending') {
          return !task.completed;
        }
        return true;
      });
    }

    // Apply sorting
    filteredTasks.sort((a, b) => {
      let aValue = a[filters.sort.field];
      let bValue = b[filters.sort.field];

      // Handle date comparisons
      if (filters.sort.field === 'createdAt' || filters.sort.field === 'dueDate') {
        aValue = new Date(aValue);
        bValue = new Date(bValue);
      }

      // Compare values based on sort direction
      if (filters.sort.direction === 'asc') {
        return aValue > bValue ? 1 : aValue < bValue ? -1 : 0;
      } else {
        return aValue < bValue ? 1 : aValue > bValue ? -1 : 0;
      }
    });

    return filteredTasks;
  }, [filters]);

  return {
    filters,
    updateFilterStatus,
    updateSortField,
    resetFilters,
    applyFilters,
  };
};