import React, { useEffect } from 'react';
import { useConversationStore } from '@/app/lib/chatbot/conversation-store'; // Updated import path
import { ChatMessage } from '@/app/lib/chatbot/types'; // Updated import path

interface ConversationHistoryProps {
  userId: string;
}

const ConversationHistory: React.FC<ConversationHistoryProps> = ({ userId }) => {
  const { messages, clearMessages, setConversation } = useConversationStore();

  useEffect(() => {
    // In a stateless architecture, conversation history is reconstructed from the backend
    // on every request. localStorage is used only for temporary UI state (e.g., caching conversation_id),
    // not for storing or replaying chat history which is owned by the backend.
  }, [userId]);

  // In a stateless architecture, we don't save conversation history to localStorage
  // as the backend is the single source of truth for conversation data
  const refreshConversation = async () => {
    // In a real implementation, we would fetch the conversation history from the backend API
    // to reconstruct the conversation state for continuity
    console.log('Reconstructing conversation from backend for continuity...');
  };

  const clearConversation = () => {
    clearMessages();
    // Only clear UI state, not business data which is stored on the backend
  };

  return (
    <div className="conversation-history-controls bg-slate-800/50 p-3 rounded-lg mb-4">
      <div className="flex flex-col sm:flex-row gap-2 mb-2">
        <button
          onClick={refreshConversation}
          className="bg-slate-600 hover:bg-slate-500 text-slate-200 px-3 py-1 rounded text-sm whitespace-nowrap"
        >
          Refresh from Backend
        </button>
        <button
          onClick={clearConversation}
          className="bg-red-600 hover:bg-red-500 text-white px-3 py-1 rounded text-sm whitespace-nowrap"
        >
          Clear UI State
        </button>
      </div>
      <p className="text-sm text-slate-400">Messages in current session: {messages.length}</p>
    </div>
  );
};

export default ConversationHistory;