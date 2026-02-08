import React, { useState } from 'react';
import { Select, MenuItem, FormControl, InputLabel, TextField, Button, Box, Typography, Chip, Autocomplete } from '@mui/material';

interface RecurrenceConfigProps {
  recurrenceRule: string;
  onRecurrenceChange: (rule: string) => void;
}

interface FrequencyOption {
  value: string;
  label: string;
}

const RecurrenceConfig: React.FC<RecurrenceConfigProps> = ({ recurrenceRule, onRecurrenceChange }) => {
  const [frequency, setFrequency] = useState<string>('WEEKLY');
  const [interval, setInterval] = useState<number>(1);
  const [daysOfWeek, setDaysOfWeek] = useState<string[]>([]);
  const [daysOfMonth, setDaysOfMonth] = useState<string>('');
  const [months, setMonths] = useState<string>('');
  const [count, setCount] = useState<string>('');
  const [untilDate, setUntilDate] = useState<string>('');

  const frequencyOptions: FrequencyOption[] = [
    { value: 'DAILY', label: 'Daily' },
    { value: 'WEEKLY', label: 'Weekly' },
    { value: 'MONTHLY', label: 'Monthly' },
    { value: 'YEARLY', label: 'Yearly' }
  ];

  const dayOptions = [
    { value: 'MO', label: 'Monday' },
    { value: 'TU', label: 'Tuesday' },
    { value: 'WE', label: 'Wednesday' },
    { value: 'TH', label: 'Thursday' },
    { value: 'FR', label: 'Friday' },
    { value: 'SA', label: 'Saturday' },
    { value: 'SU', label: 'Sunday' }
  ];

  const monthOptions = [
    { value: '1', label: 'January' },
    { value: '2', label: 'February' },
    { value: '3', label: 'March' },
    { value: '4', label: 'April' },
    { value: '5', label: 'May' },
    { value: '6', label: 'June' },
    { value: '7', label: 'July' },
    { value: '8', label: 'August' },
    { value: '9', label: 'September' },
    { value: '10', label: 'October' },
    { value: '11', label: 'November' },
    { value: '12', label: 'December' }
  ];

  const generateRRule = (): string => {
    let ruleParts = [`FREQ=${frequency}`];

    if (interval > 1) {
      ruleParts.push(`INTERVAL=${interval}`);
    }

    if (frequency === 'WEEKLY' && daysOfWeek.length > 0) {
      ruleParts.push(`BYDAY=${daysOfWeek.join(',')}`);
    }

    if (frequency === 'MONTHLY' && daysOfMonth) {
      ruleParts.push(`BYMONTHDAY=${daysOfMonth}`);
    }

    if (frequency === 'YEARLY' && months) {
      ruleParts.push(`BYMONTH=${months}`);
      if (daysOfMonth) {
        ruleParts.push(`BYMONTHDAY=${daysOfMonth}`);
      }
    }

    if (count) {
      ruleParts.push(`COUNT=${count}`);
    }

    if (untilDate) {
      // Convert date to ISO format without timezone
      const date = new Date(untilDate);
      const isoString = date.toISOString().split('T')[0];
      ruleParts.push(`UNTIL=${isoString}`);
    }

    return ruleParts.join(';');
  };

  const handleFrequencyChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    const newFreq = event.target.value;
    setFrequency(newFreq);

    // Reset dependent fields
    if (newFreq !== 'WEEKLY') {
      setDaysOfWeek([]);
    }
    if (!['MONTHLY', 'YEARLY'].includes(newFreq)) {
      setDaysOfMonth('');
    }
    if (newFreq !== 'YEARLY') {
      setMonths('');
    }

    updateRule();
  };

  const handleDaysOfWeekChange = (event: any, newValue: string[]) => {
    setDaysOfWeek(newValue);
    updateRule();
  };

  const updateRule = () => {
    const rule = generateRRule();
    onRecurrenceChange(rule);
  };

  return (
    <Box sx={{ mt: 2, p: 2, border: '1px solid #ccc', borderRadius: 1 }}>
      <Typography variant="h6" gutterBottom>
        Recurrence Configuration
      </Typography>

      <FormControl fullWidth margin="normal">
        <InputLabel>Frequency</InputLabel>
        <Select
          value={frequency}
          label="Frequency"
          onChange={handleFrequencyChange}
        >
          {frequencyOptions.map((option) => (
            <MenuItem key={option.value} value={option.value}>
              {option.label}
            </MenuItem>
          ))}
        </Select>
      </FormControl>

      <TextField
        fullWidth
        label="Interval"
        type="number"
        value={interval}
        onChange={(e) => {
          const val = parseInt(e.target.value) || 1;
          setInterval(val);
          updateRule();
        }}
        margin="normal"
        inputProps={{ min: 1 }}
      />

      {frequency === 'WEEKLY' && (
        <Autocomplete
          multiple
          options={dayOptions.map(option => option.value)}
          getOptionLabel={(option) => dayOptions.find(d => d.value === option)?.label || ''}
          value={daysOfWeek}
          onChange={handleDaysOfWeekChange}
          renderInput={(params) => <TextField {...params} label="Days of Week" margin="normal" />}
          renderOption={(props, option) => (
            <li {...props}>
              {dayOptions.find(d => d.value === option)?.label}
            </li>
          )}
          renderTags={(value, getTagProps) =>
            value.map((option, index) => (
              <Chip
                label={dayOptions.find(d => d.value === option)?.label}
                {...getTagProps({ index })}
              />
            ))
          }
        />
      )}

      {(frequency === 'MONTHLY' || frequency === 'YEARLY') && (
        <TextField
          fullWidth
          label="Day(s) of Month"
          value={daysOfMonth}
          onChange={(e) => {
            setDaysOfMonth(e.target.value);
            updateRule();
          }}
          margin="normal"
          helperText="Comma separated for multiple days (e.g., 1,15)"
        />
      )}

      {frequency === 'YEARLY' && (
        <Autocomplete
          multiple
          options={monthOptions.map(option => option.value)}
          getOptionLabel={(option) => monthOptions.find(m => m.value === option)?.label || ''}
          value={months.split(',').filter(Boolean)}
          onChange={(event, newValue) => {
            setMonths(newValue.join(','));
            updateRule();
          }}
          renderInput={(params) => <TextField {...params} label="Months" margin="normal" />}
          renderTags={(value, getTagProps) =>
            value.map((option, index) => (
              <Chip
                label={monthOptions.find(m => m.value === option)?.label}
                {...getTagProps({ index })}
              />
            ))
          }
        />
      )}

      <TextField
        fullWidth
        label="Repeat Count (optional)"
        type="number"
        value={count}
        onChange={(e) => {
          setCount(e.target.value);
          updateRule();
        }}
        margin="normal"
        inputProps={{ min: 1 }}
        helperText="Leave empty for indefinite repetition"
      />

      <TextField
        fullWidth
        label="End Date (optional)"
        type="date"
        value={untilDate}
        onChange={(e) => {
          setUntilDate(e.target.value);
          updateRule();
        }}
        margin="normal"
        InputLabelProps={{
          shrink: true,
        }}
      />

      <Box sx={{ mt: 2 }}>
        <Typography variant="subtitle2">Generated Rule:</Typography>
        <Typography variant="body2" sx={{ fontFamily: 'monospace', p: 1, bgcolor: '#f5f5f5', borderRadius: 1 }}>
          {generateRRule()}
        </Typography>
      </Box>
    </Box>
  );
};

export default RecurrenceConfig;