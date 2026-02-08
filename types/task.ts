// Task-related type definitions

export interface Tag {
  id: string;
  name: string;
  color: string;
  description?: string;
  userId?: string;
  createdAt?: string;
  updatedAt?: string;
  isActive?: boolean;
}

export interface Task {
  id: string;
  title: string;
  description: string;
  completed: boolean;
  createdAt: string; // ISO date string
  dueDate?: string; // ISO date string (optional)
  priority?: number; // 0: Low, 1: Medium, 2: High, 3: Urgent
  tags?: string[]; // Array of tag names
  recurrenceRule?: string; // RRULE format for recurring tasks
  nextOccurrence?: string; // Next occurrence date for recurring tasks
  parentTaskId?: string; // For recurring task instances
}

export interface TaskCreationPayload {
  title: string;
  description?: string;
  completed?: boolean;
  dueDate?: string;
  priority?: number;
  tags?: string[];
  recurrenceRule?: string;
}

export type FilterStatus = 'all' | 'completed' | 'pending';

export interface FilterState {
  status: FilterStatus;
}

export type SortField = 'createdAt' | 'dueDate' | 'title';
export type SortDirection = 'asc' | 'desc';

export interface SortState {
  field: SortField;
  direction: SortDirection;
}

export interface TaskFilters {
  filter: FilterState;
  sort: SortState;
}