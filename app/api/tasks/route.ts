import { NextRequest } from 'next/server';
import { Task, TaskCreationPayload } from '@/types/task';
import { taskService } from '@/lib/tasks-db';

// Helper function to validate JWT token (simplified for this example)
function validateToken(token: string | null): boolean {
  // In a real application, you would verify the JWT token here
  // For this example, we'll just check if a token exists
  return token !== null && token !== '';
}

export async function GET(request: NextRequest) {
  try {
    // Extract token from Authorization header
    const authHeader = request.headers.get('authorization');
    const token = authHeader?.split(' ')[1] || null;

    // Validate token
    if (!validateToken(token)) {
      return Response.json(
        { error: 'Unauthorized: Invalid or missing token' },
        { status: 401 }
      );
    }

    // Extract query parameters for filtering and sorting
    const searchParams = request.nextUrl.searchParams;
    const status = searchParams.get('status');
    const sort = searchParams.get('sort');

    // Get tasks from the service
    let filteredTasks = taskService.getAll(status || undefined);

    // Sort tasks if sort parameter is provided
    if (sort) {
      const [field, direction] = sort.split(':');
      if (field && direction) {
        filteredTasks.sort((a, b) => {
          let valueA = a[field as keyof Task];
          let valueB = b[field as keyof Task];

          // Handle date comparisons
          if (field === 'createdAt' || field === 'dueDate') {
            const timeA = new Date(valueA as string).getTime();
            const timeB = new Date(valueB as string).getTime();
            if (direction === 'desc') {
              return timeB - timeA;
            } else {
              return timeA - timeB;
            }
          }

          // Handle string comparisons
          if (typeof valueA === 'string' && typeof valueB === 'string') {
            if (direction === 'desc') {
              return valueB.localeCompare(valueA);
            } else {
              return valueA.localeCompare(valueB);
            }
          }

          // Handle number/boolean comparisons
          if (direction === 'desc') {
            return Number(valueB) - Number(valueA);
          } else {
            return Number(valueA) - Number(valueB);
          }
        });
      }
    }

    return Response.json(filteredTasks);
  } catch (error) {
    console.error('Error fetching tasks:', error);
    return Response.json(
      { error: 'Internal server error' },
      { status: 500 }
    );
  }
}

export async function POST(request: NextRequest) {
  try {
    // Extract token from Authorization header
    const authHeader = request.headers.get('authorization');
    const token = authHeader?.split(' ')[1] || null;

    // Validate token
    if (!validateToken(token)) {
      return Response.json(
        { error: 'Unauthorized: Invalid or missing token' },
        { status: 401 }
      );
    }

    // Parse request body
    const taskData: TaskCreationPayload = await request.json();

    // Validate task data using the same schema as the frontend
    // In a real app, you might use Zod for validation here too
    if (!taskData.title || taskData.title.trim().length === 0) {
      return Response.json(
        { error: 'Title is required' },
        { status: 400 }
      );
    }

    if (taskData.title.length > 200) {
      return Response.json(
        { error: 'Title must be less than 200 characters' },
        { status: 400 }
      );
    }

    if (taskData.description && taskData.description.length > 1000) {
      return Response.json(
        { error: 'Description must be less than 1000 characters' },
        { status: 400 }
      );
    }

    // Create new task using the service
    const newTask = taskService.create({
      title: taskData.title.trim(),
      description: taskData.description || '',
      completed: taskData.completed || false,
      dueDate: taskData.dueDate || undefined,
    });

    return Response.json(newTask, { status: 201 });
  } catch (error) {
    console.error('Error creating task:', error);
    return Response.json(
      { error: 'Internal server error' },
      { status: 500 }
    );
  }
}