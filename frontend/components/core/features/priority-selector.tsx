import React from 'react';

interface PrioritySelectorProps {
  priority: number;
  onPriorityChange: (priority: number) => void;
  size?: 'small' | 'medium';
}

const PrioritySelector: React.FC<PrioritySelectorProps> = ({
  priority,
  onPriorityChange,
  size = 'medium'
}) => {
  const priorityOptions = [
    { value: 0, label: 'Low', color: '#90EE90', bgColor: '#90EE9020' },      // Light green
    { value: 1, label: 'Medium', color: '#FFD700', bgColor: '#FFD70020' },   // Gold
    { value: 2, label: 'High', color: '#FF8C00', bgColor: '#FF8C0020' },     // Dark orange
    { value: 3, label: 'Urgent', color: '#FF4500', bgColor: '#FF450020' }    // Orange red
  ];

  const currentPriority = priorityOptions[priority] || priorityOptions[1]; // Default to Medium

  return (
    <div className="w-full">
      <label className={`block text-sm font-medium mb-2 ${
        size === 'small' ? 'text-xs' : 'text-sm'
      }`}>
        Priority
      </label>

      {/* Current Priority Display */}
      <div
        className="inline-flex items-center px-3 py-1 rounded-full text-xs font-bold mb-3"
        style={{
          backgroundColor: currentPriority.bgColor,
          color: currentPriority.color,
          border: `1px solid ${currentPriority.color}40`
        }}
      >
        <span
          className="w-2 h-2 rounded-full mr-2"
          style={{ backgroundColor: currentPriority.color }}
        ></span>
        {currentPriority.label}
      </div>

      {/* Priority Selection Buttons */}
      <div className="flex flex-wrap gap-2">
        {priorityOptions.map((option) => (
          <button
            key={option.value}
            type="button"
            onClick={() => onPriorityChange(option.value)}
            className={`px-3 py-2 rounded-lg border text-sm font-medium transition-colors ${
              priority === option.value
                ? 'border-transparent text-white'
                : 'border-gray-600 text-gray-300 hover:border-gray-500'
            }`}
            style={{
              backgroundColor: priority === option.value ? option.color : 'transparent',
              color: priority === option.value ? 'white' : option.color
            }}
          >
            {option.label}
          </button>
        ))}
      </div>
    </div>
  );
};

export default PrioritySelector;