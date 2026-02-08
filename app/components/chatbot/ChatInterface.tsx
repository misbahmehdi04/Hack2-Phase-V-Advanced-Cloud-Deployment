'use client';

import React, { useState, useEffect, useRef } from 'react';
import { useConversationStore } from '@/app/lib/chatbot/conversation-store'; // Updated import path
import { ChatMessage } from '@/app/lib/chatbot/types'; // Updated import path
import MessageDisplay from './MessageDisplay'; // Updated import path
import { getChatService } from '@/app/lib/chatbot/chat-service'; // Updated import path
import { useAuth } from '@/app/context/AuthContext'; // Use main app's auth context

interface ChatInterfaceProps {
  userId: string;
  onTaskMutation?: () => void; // Callback to notify when tasks are created/updated/deleted via chatbot
}

const ChatInterface: React.FC<ChatInterfaceProps> = ({ userId, onTaskMutation }) => {
  const { user } = useAuth(); // Get user from main app's auth context
  const { messages, addMessage, updateMessage, setLoading, error, setError } = useConversationStore();
  const [inputValue, setInputValue] = useState('');
  const [isConnected, setIsConnected] = useState(false);
  const [showTaskDropdown, setShowTaskDropdown] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const welcomeMessageAddedRef = useRef(false); // Track if welcome message has been added
  const dropdownRef = useRef<HTMLDivElement>(null);

  // Define the task templates
  const taskTemplates = [
    { id: 1, label: 'Add a task: Complete project proposal', command: 'Add a task: Complete project proposal' },
    { id: 2, label: 'Create task: Schedule dentist appointment', command: 'Create task: Schedule dentist appointment' },
    { id: 3, label: 'Add task: Buy groceries - milk, bread, eggs', command: 'Add task: Buy groceries - milk, bread, eggs' },
    { id: 4, label: 'New task: Call mom for birthday', command: 'New task: Call mom for birthday' },
    { id: 5, label: 'Add task: Finish quarterly report', command: 'Add task: Finish quarterly report' },
    { id: 6, label: 'Add high priority task: Fix critical bug in payment system', command: 'Add high priority task: Fix critical bug in payment system' },
    { id: 7, label: 'Task: Renew subscription - due next week', command: 'Task: Renew subscription - due next week' },
    { id: 8, label: 'Show me my tasks', command: 'Show me my tasks' },
    { id: 9, label: 'Mark task as done', command: 'Mark task "Complete project proposal" as done' },
    { id: 10, label: 'Update task priority', command: 'Update "Prepare presentation" to high priority' },
    { id: 11, label: 'Delete a task', command: 'Delete task "Old task"' },
    { id: 12, label: 'What tasks are due this week?', command: 'What tasks are due this week?' },
  ];

  // Handle clicks outside the dropdown to close it
  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (dropdownRef.current && !dropdownRef.current.contains(event.target as Node)) {
        setShowTaskDropdown(false);
      }
    };

    document.addEventListener('mousedown', handleClickOutside);
    return () => {
      document.removeEventListener('mousedown', handleClickOutside);
    };
  }, []);

  useEffect(() => {
    // Check authentication status from main app's context
    if (user && user.id) {
      setIsConnected(true);
      // Update the chat service token when user authenticates
      getChatService().updateToken();
      // Initialize conversation if needed - only check once when component mounts
      // Only show welcome message if it hasn't been added yet
      if (!welcomeMessageAddedRef.current && messages.length === 0) {
        const welcomeMessage: ChatMessage = {
          id: `welcome-${Date.now()}`,
          role: 'assistant',
          content: 'Hello! I\'m your AI assistant for managing tasks. How can I help you today?',
          timestamp: new Date(),
          status: 'delivered'
        };
        addMessage(welcomeMessage);
        welcomeMessageAddedRef.current = true; // Mark that welcome message has been added
      }
    } else {
      setError('Please authenticate to start chatting');
    }

    // Scroll to bottom when messages change
    scrollToBottom();
  }, [user]); // Only depend on user to avoid running multiple times

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();

    if (!inputValue.trim()) return;

    if (!user) {
      setError('Please authenticate to send messages');
      return;
    }

    // Add user message to UI immediately
    const userMessage: ChatMessage = {
      id: `user-${Date.now()}`,
      role: 'user',
      content: inputValue,
      timestamp: new Date(),
      status: 'sending'
    };

    addMessage(userMessage);
    setInputValue('');
    setLoading(true);
    setError(null);

    try {
      // Update token before sending message to ensure it's current
      getChatService().updateToken();

      // Send message to backend
      const response = await getChatService().sendMessage(userId, inputValue);

      // Update user message status to 'sent'
      updateMessage(userMessage.id, { status: 'sent' });

      // Add assistant response
      const assistantMessage: ChatMessage = {
        id: `assistant-${Date.now()}`,
        role: 'assistant',
        content: response.response,
        timestamp: new Date(),
        status: 'delivered'
      };

      addMessage(assistantMessage);

      // Handle tool calls if any - don't display system messages to user
      if (response.tool_calls && response.tool_calls.length > 0) {
        // Log the tool calls for debugging but don't show to user
        console.log('Tool calls executed:', response.tool_calls.map(tc => tc.tool_name));

        // Optionally, we can provide a friendlier message to the user based on the tool called
        const toolNames = response.tool_calls.map(tc => tc.tool_name);
        if (toolNames.includes('add_task')) {
          // The AI response should already reflect the task addition
          // Notify parent component that tasks have been mutated
          if (onTaskMutation) onTaskMutation();
        } else if (toolNames.includes('list_tasks')) {
          // The AI response should already reflect the task listing
        } else if (toolNames.includes('complete_task')) {
          // The AI response should already reflect the task completion
          // Notify parent component that tasks have been mutated
          if (onTaskMutation) onTaskMutation();
        } else if (toolNames.includes('update_task')) {
          // The AI response should already reflect the task update
          // Notify parent component that tasks have been mutated
          if (onTaskMutation) onTaskMutation();
        } else if (toolNames.includes('delete_task')) {
          // The AI response should already reflect the task deletion
          // Notify parent component that tasks have been mutated
          if (onTaskMutation) onTaskMutation();
        }
      }

      // Update conversation ID if provided
      if (response.conversation_id) {
        // We could store this in the conversation state if needed
      }
    } catch (err) {
      console.error('Error sending message:', err);
      setError(err instanceof Error ? err.message : 'Failed to send message');

      // Update user message status to 'error'
      updateMessage(userMessage.id, { status: 'error' });
    } finally {
      setLoading(false);
    }
  };

  // Handle clicking on a task template
  const handleTaskTemplateClick = (command: string) => {
    setInputValue(command);
    setShowTaskDropdown(false);
  };

  return (
    <div className="chat-container bg-slate-800/50 rounded-xl p-4 sm:p-6 max-w-4xl w-full">
      <div className="chat-header mb-4 flex items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <div className="bg-gradient-to-r from-blue-500 to-purple-600 p-2 rounded-full">
            <svg xmlns="http://www.w3.org/2000/svg" className="h-5 w-5 sm:h-6 sm:w-6 text-white" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M8 10h.01M12 10h.01M16 10h.01M9 16H5a2 2 0 01-2-2V6a2 2 0 012-2h14a2 2 0 012 2v8a2 2 0 01-2 2h-5l-5 5v-5z" />
            </svg>
          </div>
          <div>
            <h2 className="text-lg sm:text-xl font-semibold text-slate-100">Todo AI Chatbot</h2>
            <p className="text-xs sm:text-sm text-slate-400 flex items-center gap-1">
              <span className={`inline-block w-2 h-2 rounded-full ${isConnected ? 'bg-green-500' : 'bg-red-500'}`}></span>
              Status: {isConnected ? 'Connected' : 'Disconnected'}
            </p>
          </div>
        </div>

        {/* Task Templates Dropdown Button */}
        <div className="relative" ref={dropdownRef}>
          <button
            type="button"
            onClick={() => setShowTaskDropdown(!showTaskDropdown)}
            className="bg-gradient-to-r from-emerald-500 to-teal-600 hover:from-emerald-600 hover:to-teal-700 text-white px-4 py-2 rounded-lg transition-all duration-200 flex items-center gap-2"
          >
            <svg xmlns="http://www.w3.org/2000/svg" className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2" />
            </svg>
            <span className="hidden sm:inline text-sm">Tasks</span>
          </button>

          {/* Dropdown Menu */}
          {showTaskDropdown && (
            <div className="absolute right-0 mt-2 w-80 max-h-80 bg-slate-800 border border-slate-700 rounded-lg shadow-lg z-10 overflow-y-auto">
              <div className="p-2">
                <div className="px-3 py-2 text-xs font-semibold text-slate-400 uppercase tracking-wider">
                  Quick Task Templates
                </div>
                {taskTemplates.map((template) => (
                  <button
                    key={template.id}
                    onClick={() => handleTaskTemplateClick(template.command)}
                    className="w-full text-left px-3 py-2 text-sm text-slate-200 hover:bg-slate-700 rounded-md transition-colors duration-150"
                  >
                    {template.label}
                  </button>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>

      <div className="chat-messages bg-slate-900/50 rounded-lg p-4 mb-4 h-60 sm:h-72 md:h-80 lg:h-96 overflow-y-auto">
        {messages.map((message) => (
          <MessageDisplay key={message.id} message={message} />
        ))}
        <div ref={messagesEndRef} />
      </div>

      {error && (
        <div className="error-message bg-red-900/30 border border-red-700/50 text-red-300 px-4 py-3 rounded-lg mb-4">
          Error: {error}
        </div>
      )}

      <div className="chat-input-area">
        <form onSubmit={handleSubmit} className="flex flex-col sm:flex-row gap-2">
          <input
            type="text"
            value={inputValue}
            onChange={(e) => setInputValue(e.target.value)}
            placeholder="Ask me to add, list, update, or complete tasks..."
            disabled={!isConnected}
            className="flex-1 border border-slate-600 bg-slate-800 text-slate-100 rounded-lg px-4 py-3 focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
          />
          <button
            type="submit"
            disabled={!isConnected || !inputValue.trim()}
            className="bg-gradient-to-r from-blue-500 to-purple-600 hover:from-blue-600 hover:to-purple-700 text-white px-6 py-3 rounded-lg disabled:opacity-50 transition-all duration-200 flex items-center gap-2 whitespace-nowrap"
          >
            <svg xmlns="http://www.w3.org/2000/svg" className="h-5 w-5" viewBox="0 0 20 20" fill="currentColor">
              <path fillRule="evenodd" d="M10.293 3.293a1 1 0 011.414 0l6 6a1 1 0 010 1.414l-6 6a1 1 0 01-1.414-1.414L14.586 11H3a1 1 0 110-2h11.586l-4.293-4.293a1 1 0 010-1.414z" clipRule="evenodd" />
            </svg>
            <span className="hidden sm:inline">Send</span>
            <span className="sm:hidden">Send</span>
          </button>
        </form>
      </div>
    </div>
  );
};

export default ChatInterface;