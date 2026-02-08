import React, { useState } from 'react';
import {
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  Box,
  Typography,
  Chip,
  Slider,
  ToggleButton,
  ToggleButtonGroup
} from '@mui/material';

interface PrioritySelectorProps {
  priority: number;
  onPriorityChange: (priority: number) => void;
  label?: string;
  disabled?: boolean;
  showLabels?: boolean;
  size?: 'small' | 'medium';
}

interface PriorityOption {
  value: number;
  label: string;
  color: string;
  description: string;
}

const priorityOptions: PriorityOption[] = [
  {
    value: 0,
    label: 'Low',
    color: '#90EE90',  // Light green
    description: 'Low priority - can be done when convenient'
  },
  {
    value: 1,
    label: 'Medium',
    color: '#FFD700',  // Gold
    description: 'Medium priority - should be done soon'
  },
  {
    value: 2,
    label: 'High',
    color: '#FF8C00',  // Dark orange
    description: 'High priority - important to complete soon'
  },
  {
    value: 3,
    label: 'Urgent',
    color: '#FF4500',  // Orange red
    description: 'Urgent priority - requires immediate attention'
  }
];

const PrioritySelector: React.FC<PrioritySelectorProps> = ({
  priority,
  onPriorityChange,
  label = "Priority",
  disabled = false,
  showLabels = true,
  size = 'medium'
}) => {
  const [selectedPriority, setSelectedPriority] = useState<number>(priority);

  const handlePriorityChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    const newPriority = parseInt(event.target.value);
    setSelectedPriority(newPriority);
    onPriorityChange(newPriority);
  };

  const handleSliderChange = (event: Event, newValue: number | number[]) => {
    const newPriority = Array.isArray(newValue) ? newValue[0] : newValue;
    setSelectedPriority(newPriority);
    onPriorityChange(newPriority);
  };

  const handleToggleButtonChange = (
    event: React.MouseEvent<HTMLElement>,
    newPriority: number | null
  ) => {
    if (newPriority !== null) {
      setSelectedPriority(newPriority);
      onPriorityChange(newPriority);
    }
  };

  const getPriorityInfo = (priorityValue: number) => {
    return priorityOptions.find(option => option.value === priorityValue) || priorityOptions[1]; // Default to Medium
  };

  const currentPriorityInfo = getPriorityInfo(selectedPriority);

  return (
    <Box sx={{ width: '100%', mb: 2 }}>
      <Typography variant="subtitle2" gutterBottom>
        {label}
      </Typography>

      {/* Visual indicator of current priority */}
      <Box sx={{ display: 'flex', alignItems: 'center', mb: 1 }}>
        <Chip
          label={`${currentPriorityInfo.label} Priority`}
          sx={{
            backgroundColor: currentPriorityInfo.color,
            color: 'white',
            fontWeight: 'bold',
            fontSize: size === 'small' ? '0.75rem' : '0.875rem'
          }}
        />
        {showLabels && (
          <Typography variant="caption" sx={{ ml: 1, color: 'text.secondary' }}>
            {currentPriorityInfo.description}
          </Typography>
        )}
      </Box>

      {/* Toggle Button Group for priority selection */}
      <ToggleButtonGroup
        value={selectedPriority}
        exclusive
        onChange={handleToggleButtonChange}
        aria-label="task priority"
        disabled={disabled}
        size={size}
        sx={{ mb: 2 }}
      >
        {priorityOptions.map((option) => (
          <ToggleButton
            key={option.value}
            value={option.value}
            aria-label={option.label.toLowerCase()}
            sx={{
              border: `2px solid ${option.color}`,
              '&.Mui-selected': {
                backgroundColor: option.color,
                color: 'white',
                '&:hover': {
                  backgroundColor: option.color,
                }
              },
              '&:not(.Mui-selected)': {
                color: option.color,
              }
            }}
          >
            {option.label}
          </ToggleButton>
        ))}
      </ToggleButtonGroup>

      {/* Alternative: Dropdown selector */}
      <FormControl fullWidth size={size} disabled={disabled}>
        <InputLabel>Priority Level</InputLabel>
        <Select
          value={selectedPriority}
          label="Priority Level"
          onChange={handlePriorityChange}
          sx={{
            '& .MuiOutlinedInput-root': {
              '& fieldset': {
                borderColor: currentPriorityInfo.color,
              },
              '&:hover fieldset': {
                borderColor: currentPriorityInfo.color,
              },
              '&.Mui-focused fieldset': {
                borderColor: currentPriorityInfo.color,
              },
            }
          }}
        >
          {priorityOptions.map((option) => (
            <MenuItem key={option.value} value={option.value}>
              <Box sx={{ display: 'flex', alignItems: 'center' }}>
                <Box
                  sx={{
                    width: 12,
                    height: 12,
                    borderRadius: '50%',
                    backgroundColor: option.color,
                    mr: 1
                  }}
                />
                <strong>{option.label}:</strong> {option.description}
              </Box>
            </MenuItem>
          ))}
        </Select>
      </FormControl>

      {/* Slider for priority selection */}
      <Box sx={{ mt: 2 }}>
        <Typography variant="caption" gutterBottom>
          Priority Level: {currentPriorityInfo.label}
        </Typography>
        <Slider
          value={selectedPriority}
          onChange={handleSliderChange}
          min={0}
          max={3}
          step={1}
          marks={[
            { value: 0, label: 'Low' },
            { value: 1, label: 'Med' },
            { value: 2, label: 'High' },
            { value: 3, label: 'Urgent' }
          ]}
          valueLabelDisplay="auto"
          disabled={disabled}
          sx={{
            color: currentPriorityInfo.color,
            '& .MuiSlider-valueLabel': {
              backgroundColor: currentPriorityInfo.color,
            }
          }}
        />
      </Box>

      {/* Priority Legend */}
      <Box sx={{ display: 'flex', justifyContent: 'space-between', mt: 1 }}>
        {priorityOptions.map((option) => (
          <Box key={option.value} sx={{ textAlign: 'center', flex: 1 }}>
            <Box
              sx={{
                width: 10,
                height: 10,
                backgroundColor: option.color,
                borderRadius: '50%',
                mx: 'auto',
                mb: 0.5
              }}
            />
            <Typography variant="caption" sx={{ fontSize: '0.7rem' }}>
              {option.label}
            </Typography>
          </Box>
        ))}
      </Box>
    </Box>
  );
};

export default PrioritySelector;