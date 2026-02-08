import { z } from 'zod';

// Zod schema for task validation
export const taskSchema = z.object({
  title: z
    .string({ required_error: 'Title is required' })
    .min(1, { message: 'Title is required' })
    .max(200, { message: 'Title must be less than 200 characters' }),
  description: z
    .string()
    .max(1000, { message: 'Description must be less than 1000 characters' })
    .optional()
    .nullable()
    .transform((val) => val ?? undefined),
  dueDate: z
    .string()
    .regex(/^\d{4}-\d{2}-\d{2}$/, { message: 'Please select a valid date' })
    .optional()
    .nullable()
    .transform((val) => val ?? undefined),
  priority: z.number().optional(),
  tags: z.array(z.string()).optional(),
  recurrenceRule: z.string().optional(),
});

export type TaskFormValues = z.infer<typeof taskSchema>;