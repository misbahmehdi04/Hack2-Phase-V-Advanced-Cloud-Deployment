'use client';

import React from 'react';

interface FilterControlsProps {
  statusFilter: 'all' | 'pending' | 'completed';
  onStatusChange: (status: 'all' | 'pending' | 'completed') => void;
}

const FilterControls: React.FC<FilterControlsProps> = ({ statusFilter, onStatusChange }) => {
  const statusOptions = [
    { value: 'all', label: 'All Tasks' },
    { value: 'pending', label: 'Pending' },
    { value: 'completed', label: 'Completed' },
  ];

  return (
    <div className="w-full p-4 bg-slate-900/60 backdrop-blur-sm rounded-lg border border-slate-700/50">
      <div className="flex flex-col sm:flex-row sm:items-center sm:space-x-4 gap-2">
        <label htmlFor="status-filter" className="text-sm font-medium text-slate-300 flex-shrink-0">
          Filter by Status:
        </label>
        <select
          id="status-filter"
          value={statusFilter}
          onChange={(e) => onStatusChange(e.target.value as 'all' | 'pending' | 'completed')}
          className="w-full sm:w-auto bg-slate-800 border border-slate-600 rounded-lg px-3 py-2 text-sm
            focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500
            text-slate-200 hover:border-slate-500 transition-colors duration-200 cursor-pointer"
          aria-label="Filter tasks by status"
        >
          {statusOptions.map((option) => (
            <option key={option.value} value={option.value} className="bg-slate-800 text-slate-200">
              {option.label}
            </option>
          ))}
        </select>
      </div>
    </div>
  );
};

export default FilterControls;