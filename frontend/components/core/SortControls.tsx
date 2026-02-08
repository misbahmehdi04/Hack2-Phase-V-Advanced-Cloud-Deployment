'use client';

import React from 'react';

interface SortControlsProps {
  sortField: 'createdAt' | 'title' | 'dueDate';
  sortDirection: 'asc' | 'desc';
  onSortChange: (field: 'createdAt' | 'title' | 'dueDate', direction: 'asc' | 'desc') => void;
}

const SortControls: React.FC<SortControlsProps> = ({
  sortField,
  sortDirection,
  onSortChange
}) => {
  const sortOptions = [
    { value: 'createdAt', label: 'Created Date' },
    { value: 'title', label: 'Title' },
    { value: 'dueDate', label: 'Due Date' },
  ];

  const handleFieldChange = (field: 'createdAt' | 'title' | 'dueDate') => {
    // If the same field is selected, just toggle direction
    if (field === sortField) {
      onSortChange(field, sortDirection === 'asc' ? 'desc' : 'asc');
    } else {
      // If new field, default to ascending
      onSortChange(field, 'asc');
    }
  };

  return (
    <div className="w-full p-4 bg-slate-900/60 backdrop-blur-sm rounded-lg border border-slate-700/50">
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        <div className="flex flex-col">
          <label htmlFor="sort-field" className="text-sm font-medium text-slate-300 mb-1">
            Sort by:
          </label>
          <select
            id="sort-field"
            value={sortField}
            onChange={(e) => handleFieldChange(e.target.value as 'createdAt' | 'title' | 'dueDate')}
            className="bg-slate-800 border border-slate-600 rounded-lg px-3 py-2 text-sm
              focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500
              text-slate-200 hover:border-slate-500 transition-colors duration-200 cursor-pointer"
            aria-label="Select field to sort by"
          >
            {sortOptions.map((option) => (
              <option key={option.value} value={option.value} className="bg-slate-800 text-slate-200">
                {option.label}
              </option>
            ))}
          </select>
        </div>

        <div className="flex flex-col">
          <label htmlFor="sort-direction" className="text-sm font-medium text-slate-300 mb-1">
            Direction:
          </label>
          <select
            id="sort-direction"
            value={sortDirection}
            onChange={(e) => onSortChange(sortField, e.target.value as 'asc' | 'desc')}
            className="bg-slate-800 border border-slate-600 rounded-lg px-3 py-2 text-sm
              focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500
              text-slate-200 hover:border-slate-500 transition-colors duration-200 cursor-pointer"
            aria-label="Select sort direction"
          >
            <option value="asc" className="bg-slate-800 text-slate-200">Ascending</option>
            <option value="desc" className="bg-slate-800 text-slate-200">Descending</option>
          </select>
        </div>

        <div className="flex items-end">
          <button
            onClick={() => onSortChange(sortField, sortDirection === 'asc' ? 'desc' : 'asc')}
            className="w-full px-3 py-2 bg-gradient-to-r from-indigo-600 to-violet-600 text-white text-sm rounded-lg
              hover:from-indigo-500 hover:to-violet-500 transition-all duration-200 transform hover:scale-[1.01] active:scale-[0.99]
              shadow-lg shadow-indigo-500/20"
            aria-label={`Sort ${sortDirection === 'asc' ? 'descending' : 'ascending'}`}
          >
            {sortDirection === 'asc' ? '↑ Ascending' : '↓ Descending'}
          </button>
        </div>
      </div>
    </div>
  );
};

export default SortControls;