import React, { useState } from 'react';

interface RecurringTaskConfigProps {
  recurrenceRule: string;
  onRecurrenceChange: (rule: string) => void;
  size?: 'small' | 'medium';
}

const RecurringTaskConfig: React.FC<RecurringTaskConfigProps> = ({
  recurrenceRule,
  onRecurrenceChange,
  size = 'medium'
}) => {
  const [frequency, setFrequency] = useState<string>(recurrenceRule || '');
  const [interval, setInterval] = useState<number>(1);

  const frequencyOptions = [
    { value: '', label: 'None' },
    { value: 'DAILY', label: 'Daily' },
    { value: 'WEEKLY', label: 'Weekly' },
    { value: 'MONTHLY', label: 'Monthly' },
    { value: 'YEARLY', label: 'Yearly' }
  ];

  const handleFrequencyChange = (e: React.ChangeEvent<HTMLSelectElement>) => {
    const newFreq = e.target.value;
    setFrequency(newFreq);
    onRecurrenceChange(newFreq);
  };

  const handleIntervalChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const newInterval = parseInt(e.target.value) || 1;
    setInterval(newInterval);
    // Update the rule with frequency and interval
    if (frequency) {
      const rule = `${frequency}/${newInterval}`;
      onRecurrenceChange(rule);
    }
  };

  return (
    <div className="w-full">
      <label className={`block text-sm font-medium mb-2 ${
        size === 'small' ? 'text-xs' : 'text-sm'
      }`}>
        Recurrence Pattern
      </label>

      <div className="flex flex-wrap gap-2 items-center">
        <div className={`flex-1 ${size === 'small' ? 'text-sm' : 'text-base'}`}>
          <select
            value={frequency}
            onChange={handleFrequencyChange}
            className={`w-full px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 ${
              size === 'small' ? 'text-sm' : 'text-base'
            }`}
          >
            {frequencyOptions.map((option) => (
              <option key={option.value} value={option.value}>
                {option.label}
              </option>
            ))}
          </select>
        </div>

        {frequency && (
          <div className={`${size === 'small' ? 'text-sm' : 'text-base'}`}>
            <input
              type="number"
              value={interval}
              onChange={handleIntervalChange}
              min="1"
              className={`w-20 px-3 py-2 bg-slate-800 border border-slate-700 rounded-lg focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-indigo-500 ${
                size === 'small' ? 'text-sm' : 'text-base'
              }`}
            />
          </div>
        )}
      </div>
    </div>
  );
};

export default RecurringTaskConfig;