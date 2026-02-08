import React, { useState } from 'react';
import {
  TextField,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  Box,
  Typography,
  IconButton,
  PopoverOrigin
} from '@mui/material';
import { DatePicker, TimePicker, LocalizationProvider } from '@mui/x-date-pickers';
import { AdapterDayjs } from '@mui/x-date-pickers/AdapterDayjs';
import dayjs, { Dayjs } from 'dayjs';
import utc from 'dayjs/plugin/utc';
import timezone from 'dayjs/plugin/timezone';
import 'dayjs/locale/en';

// Extend dayjs with plugins
dayjs.extend(utc);
dayjs.extend(timezone);

interface DueDatePickerProps {
  dueDate: Dayjs | null;
  timezone: string;
  onDateChange: (date: Dayjs | null) => void;
  onTimezoneChange: (timezone: string) => void;
  label?: string;
  disabled?: boolean;
}

const DueDatePicker: React.FC<DueDatePickerProps> = ({
  dueDate,
  timezone,
  onDateChange,
  onTimezoneChange,
  label = "Due Date & Time",
  disabled = false
}) => {
  const [anchorEl, setAnchorEl] = useState<HTMLButtonElement | null>(null);

  // Common timezones for the dropdown
  const commonTimezones = [
    'UTC',
    'America/New_York',
    'America/Chicago',
    'America/Denver',
    'America/Los_Angeles',
    'Europe/London',
    'Europe/Paris',
    'Europe/Berlin',
    'Asia/Tokyo',
    'Asia/Shanghai',
    'Asia/Kolkata',
    'Australia/Sydney',
  ];

  const handleDateChange = (newDate: Dayjs | null) => {
    if (newDate && dueDate) {
      // Preserve the time component when date changes
      newDate = newDate.hour(dueDate.hour()).minute(dueDate.minute());
    }
    onDateChange(newDate);
  };

  const handleTimeChange = (newTime: Dayjs | null) => {
    if (newTime && dueDate) {
      // Preserve the date component when time changes
      newTime = newTime.date(dueDate.date()).month(dueDate.month()).year(dueDate.year());
    }
    onDateChange(newTime);
  };

  const handleQuickSelect = (daysToAdd: number) => {
    const newDate = dayjs().add(daysToAdd, 'day').tz(timezone);
    onDateChange(newDate);
    setAnchorEl(null);
  };

  const openTimezoneMenu = (event: React.MouseEvent<HTMLButtonElement>) => {
    setAnchorEl(event.currentTarget);
  };

  const closeTimezoneMenu = () => {
    setAnchorEl(null);
  };

  const handleTimezoneSelect = (tz: string) => {
    onTimezoneChange(tz);
    closeTimezoneMenu();
  };

  return (
    <LocalizationProvider dateAdapter={AdapterDayjs} adapterLocale="en">
      <Box sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
        <Typography variant="subtitle2">{label}</Typography>

        <Box sx={{ display: 'flex', gap: 1, alignItems: 'center', flexWrap: 'wrap' }}>
          <DatePicker
            label="Date"
            value={dueDate}
            onChange={handleDateChange}
            disabled={disabled}
            slotProps={{
              textField: {
                size: 'small',
                fullWidth: false,
              }
            }}
          />

          <TimePicker
            label="Time"
            value={dueDate}
            onChange={handleTimeChange}
            disabled={disabled}
            slotProps={{
              textField: {
                size: 'small',
                fullWidth: false,
              }
            }}
          />

          <FormControl size="small" sx={{ minWidth: 150 }}>
            <InputLabel>Timezone</InputLabel>
            <Select
              value={timezone}
              label="Timezone"
              onChange={(e) => onTimezoneChange(e.target.value)}
              disabled={disabled}
            >
              {commonTimezones.map((tz) => (
                <MenuItem key={tz} value={tz}>
                  {tz}
                </MenuItem>
              ))}
            </Select>
          </FormControl>
        </Box>

        {/* Quick selection buttons */}
        <Box sx={{ display: 'flex', gap: 1, flexWrap: 'wrap' }}>
          <IconButton
            size="small"
            onClick={() => handleQuickSelect(0)}
            disabled={disabled}
            sx={{
              backgroundColor: dueDate && dayjs().tz(timezone).isSame(dueDate, 'day') ? 'primary.light' : 'inherit',
              '&:hover': { backgroundColor: 'primary.light' }
            }}
          >
            <Typography variant="caption">Today</Typography>
          </IconButton>

          <IconButton
            size="small"
            onClick={() => handleQuickSelect(1)}
            disabled={disabled}
            sx={{
              backgroundColor: dueDate && dayjs().tz(timezone).add(1, 'day').isSame(dueDate, 'day') ? 'primary.light' : 'inherit',
              '&:hover': { backgroundColor: 'primary.light' }
            }}
          >
            <Typography variant="caption">Tomorrow</Typography>
          </IconButton>

          <IconButton
            size="small"
            onClick={() => handleQuickSelect(7)}
            disabled={disabled}
            sx={{
              backgroundColor: dueDate && dayjs().tz(timezone).add(7, 'day').isSame(dueDate, 'day') ? 'primary.light' : 'inherit',
              '&:hover': { backgroundColor: 'primary.light' }
            }}
          >
            <Typography variant="caption">Next Week</Typography>
          </IconButton>

          <IconButton
            size="small"
            onClick={() => onDateChange(null)}
            disabled={disabled || !dueDate}
            color="secondary"
          >
            <Typography variant="caption">Clear</Typography>
          </IconButton>
        </Box>

        {/* Display the due date in the selected timezone */}
        {dueDate && (
          <Box sx={{ mt: 1, p: 1, backgroundColor: '#f5f5f5', borderRadius: 1 }}>
            <Typography variant="caption" color="text.secondary">
              Selected: {dueDate.tz(timezone).format('YYYY-MM-DD HH:mm:ss')} ({timezone})
            </Typography>
          </Box>
        )}
      </Box>
    </LocalizationProvider>
  );
};

export default DueDatePicker;