import React from 'react';
import { ChatMessage } from '@/app/lib/chatbot/types'; // Updated import path

interface MessageDisplayProps {
  message: ChatMessage;
}

const MessageDisplay: React.FC<MessageDisplayProps> = ({ message }) => {
  const getMessageClass = () => {
    switch (message.role) {
      case 'user':
        return 'bg-blue-900/30 border-l-4 border-blue-500 p-4 mb-3 rounded-lg';
      case 'assistant':
        return 'bg-emerald-900/30 border-l-4 border-emerald-500 p-4 mb-3 rounded-lg';
      case 'system':
        return 'bg-amber-900/30 border-l-4 border-amber-500 p-4 mb-3 rounded-lg text-sm';
      default:
        return 'bg-slate-700/30 border border-slate-600 p-4 mb-3 rounded-lg';
    }
  };

  const getRoleLabel = () => {
    switch (message.role) {
      case 'user':
        return 'You';
      case 'assistant':
        return 'Assistant';
      case 'system':
        return 'System';
      default:
        return 'Message';
    }
  };

  const getRoleIcon = () => {
    switch (message.role) {
      case 'user':
        return (
          <svg xmlns="http://www.w3.org/2000/svg" className="h-5 w-5 text-blue-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z" />
          </svg>
        );
      case 'assistant':
        return (
          <svg xmlns="http://www.w3.org/2000/svg" className="h-5 w-5 text-emerald-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z" />
          </svg>
        );
      case 'system':
        return (
          <svg xmlns="http://www.w3.org/2000/svg" className="h-5 w-5 text-amber-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0 002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0 001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0 00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0 00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0 00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0 00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0 001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07 2.572-1.065z" />
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
          </svg>
        );
      default:
        return null;
    }
  };

  return (
    <div className={getMessageClass()}>
      <div className="flex items-start gap-2">
        <div className="mt-1">
          {getRoleIcon()}
        </div>
        <div className="flex-1">
          <div className="font-semibold text-slate-200 mb-1">{getRoleLabel()}</div>
          <div className="message-content text-slate-300">{message.content}</div>
          <div className="message-meta mt-1 text-xs text-slate-400">
            <small>
              {message.timestamp.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
              {message.status && ` • ${message.status}`}
            </small>
          </div>
        </div>
      </div>
    </div>
  );
};

export default MessageDisplay;