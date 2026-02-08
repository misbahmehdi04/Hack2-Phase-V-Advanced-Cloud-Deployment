import React, { InputHTMLAttributes } from 'react';

interface InputProps extends InputHTMLAttributes<HTMLInputElement> {
  label?: string;
  error?: string;
}

export function Input({
  label,
  error,
  id,
  className = '',
  ...props
}: InputProps) {
  return (
    <div>
      {label && (
        <label htmlFor={id} className="block text-sm font-semibold text-gray-200 mb-2">
          {label}
        </label>
      )}
      <div className="mt-1">
        <input
          id={id}
          className={`w-full px-4 py-3 bg-zinc-800 text-white placeholder:text-zinc-400 border border-zinc-600 rounded-lg shadow-sm
            focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500
            hover:border-zinc-500 transition-all duration-200
            disabled:opacity-50 disabled:cursor-not-allowed
            ${className}`}
          {...props}
        />
      </div>
      {error && (
        <p className="mt-1 text-sm text-red-400">{error}</p>
      )}
    </div>
  );
}
