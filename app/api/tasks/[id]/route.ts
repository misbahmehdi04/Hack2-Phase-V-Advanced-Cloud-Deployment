import { NextRequest } from 'next/server';
import { Task } from '@/types/task';
import { taskService } from '@/lib/tasks-db';

// Helper function to validate JWT token (simplified for this example)
function validateToken(token: string | null): boolean {
  // In a real application, you would verify the JWT token here
  // For this example, we'll just check if a token exists
  return token !== null && token !== '';
}

export async function GET(request: NextRequest, { params }: { params: { id: string } }) {
  try {
    const { id } = params;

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

    // Find the task using the service
    const task = taskService.getById(id);
    if (!task) {
      return Response.json(
        { error: 'Task not found' },
        { status: 404 }
      );
    }

    return Response.json(task);
  } catch (error) {
    console.error('Error fetching task:', error);
    return Response.json(
      { error: 'Internal server error' },
      { status: 500 }
    );
  }
}

export async function PUT(request: NextRequest, { params }: { params: { id: string } }) {
  try {
    const { id } = params;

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
    const updates: Partial<Task> = await request.json();

    // Validate the updates if title is included
    if (updates.title !== undefined) {
      if (!updates.title || updates.title.trim().length === 0) {
        return Response.json(
          { error: 'Title is required' },
          { status: 400 }
        );
      }

      if (updates.title.length > 200) {
        return Response.json(
          { error: 'Title must be less than 200 characters' },
          { status: 400 }
        );
      }
    }

    if (updates.description && updates.description.length > 1000) {
      return Response.json(
        { error: 'Description must be less than 1000 characters' },
        { status: 400 }
      );
    }

    // Update the task using the service
    const updatedTask = taskService.update(id, updates);
    if (!updatedTask) {
      return Response.json(
        { error: 'Task not found' },
        { status: 404 }
      );
    }

    return Response.json(updatedTask);
  } catch (error) {
    console.error('Error updating task:', error);
    return Response.json(
      { error: 'Internal server error' },
      { status: 500 }
    );
  }
}

export async function DELETE(request: NextRequest, { params }: { params: { id: string } }) {
  try {
    const { id } = params;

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

    // Delete the task using the service
    const deleted = taskService.delete(id);
    if (!deleted) {
      return Response.json(
        { error: 'Task not found' },
        { status: 404 }
      );
    }

    // Return 204 No Content for successful deletion
    return new Response(null, { status: 204 });
  } catch (error) {
    console.error('Error deleting task:', error);
    return Response.json(
      { error: 'Internal server error' },
      { status: 500 }
    );
  }
}