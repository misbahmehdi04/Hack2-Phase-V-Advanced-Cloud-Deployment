import React, { useState, useEffect, useMemo } from 'react';
import {
  Box,
  TextField,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  Chip,
  Autocomplete,
  Slider,
  Checkbox,
  ListItemText,
  InputAdornment,
  IconButton,
  Collapse,
  Divider,
  Typography,
  Button,
  Grid,
  ToggleButton,
  ToggleButtonGroup
} from '@mui/material';
import { DatePicker } from '@mui/x-date-pickers/DatePicker';
import { LocalizationProvider } from '@mui/x-date-pickers/LocalizationProvider';
import { AdapterDayjs } from '@mui/x-date-pickers/AdapterDayjs';
import dayjs, { Dayjs } from 'dayjs';
import SearchIcon from '@mui/icons-material/Search';
import FilterListIcon from '@mui/icons-material/FilterList';
import CloseIcon from '@mui/icons-material/Close';
import TuneIcon from '@mui/icons-material/Tune';

interface TaskFilter {
  titleContains?: string;
  descriptionContains?: string;
  tags?: string[];
  allTags?: string[];
  excludeTags?: string[];
  dueAfter?: Dayjs | null;
  dueBefore?: Dayjs | null;
  priorityMin?: number;
  priorityMax?: number;
  completed?: boolean | null;
  createdAfter?: Dayjs | null;
  createdBefore?: Dayjs | null;
  updatedAfter?: Dayjs | null;
  updatedBefore?: Dayjs | null;
  searchQuery?: string;
}

interface SearchAndFilterProps {
  allTags: string[];
  onFilterChange: (filters: TaskFilter) => void;
  initialFilters?: TaskFilter;
  compactMode?: boolean;
}

const SearchAndFilter: React.FC<SearchAndFilterProps> = ({
  allTags,
  onFilterChange,
  initialFilters = {},
  compactMode = false
}) => {
  const [filters, setFilters] = useState<TaskFilter>(initialFilters);
  const [showAdvancedFilters, setShowAdvancedFilters] = useState(false);
  const [searchQuery, setSearchQuery] = useState(initialFilters.searchQuery || '');

  // Update filters when initialFilters change
  useEffect(() => {
    setFilters(initialFilters);
    setSearchQuery(initialFilters.searchQuery || '');
  }, [initialFilters]);

  // Handle search query change
  const handleSearchChange = (event: React.ChangeEvent<HTMLInputElement>) => {
    const query = event.target.value;
    setSearchQuery(query);

    const newFilters = { ...filters, searchQuery: query };
    setFilters(newFilters);
    onFilterChange(newFilters);
  };

  // Handle filter changes
  const handleFilterChange = (field: keyof TaskFilter, value: any) => {
    const newFilters = { ...filters, [field]: value };
    setFilters(newFilters);
    onFilterChange(newFilters);
  };

  // Handle tag changes
  const handleTagChange = (field: 'tags' | 'allTags' | 'excludeTags', values: string[]) => {
    const newFilters = { ...filters, [field]: values };
    setFilters(newFilters);
    onFilterChange(newFilters);
  };

  // Handle date changes
  const handleDateChange = (field: 'dueAfter' | 'dueBefore' | 'createdAfter' | 'createdBefore' | 'updatedAfter' | 'updatedBefore', date: Dayjs | null) => {
    const newFilters = { ...filters, [field]: date };
    setFilters(newFilters);
    onFilterChange(newFilters);
  };

  // Clear all filters
  const clearAllFilters = () => {
    const clearedFilters: TaskFilter = {
      searchQuery: ''
    };
    setFilters(clearedFilters);
    setSearchQuery('');
    onFilterChange(clearedFilters);
  };

  // Priority options
  const priorityOptions = [
    { value: 0, label: 'Low' },
    { value: 1, label: 'Medium' },
    { value: 2, label: 'High' },
    { value: 3, label: 'Urgent' }
  ];

  // Memoize filtered tag options to avoid unnecessary re-renders
  const filteredTagOptions = useMemo(() => {
    return allTags.filter(tag =>
      !filters.tags?.includes(tag) &&
      !filters.allTags?.includes(tag) &&
      !filters.excludeTags?.includes(tag)
    );
  }, [allTags, filters.tags, filters.allTags, filters.excludeTags]);

  return (
    <Box sx={{ width: '100%', mb: 2 }}>
      {/* Search Bar */}
      <Grid container spacing={2} alignItems="center">
        <Grid item xs={compactMode ? 12 : 8}>
          <TextField
            fullWidth
            value={searchQuery}
            onChange={handleSearchChange}
            placeholder="Search tasks by title, description, or tags..."
            variant="outlined"
            size={compactMode ? "small" : "medium"}
            InputProps={{
              startAdornment: (
                <InputAdornment position="start">
                  <SearchIcon color="action" />
                </InputAdornment>
              ),
              endAdornment: searchQuery && (
                <InputAdornment position="end">
                  <IconButton onClick={() => handleFilterChange('searchQuery', '')} size="small">
                    <CloseIcon fontSize="small" />
                  </IconButton>
                </InputAdornment>
              )
            }}
          />
        </Grid>

        {!compactMode && (
          <Grid item xs={4}>
            <Box sx={{ display: 'flex', justifyContent: 'flex-end', gap: 1 }}>
              <Button
                startIcon={showAdvancedFilters ? <CloseIcon /> : <TuneIcon />}
                onClick={() => setShowAdvancedFilters(!showAdvancedFilters)}
                variant={showAdvancedFilters ? "contained" : "outlined"}
                size="small"
              >
                {showAdvancedFilters ? "Hide Filters" : "Filters"}
              </Button>
              {(filters.tags?.length || filters.allTags?.length || filters.excludeTags?.length ||
                filters.dueAfter || filters.dueBefore || filters.priorityMin !== undefined ||
                filters.priorityMax !== undefined || filters.completed !== undefined) && (
                <Button
                  startIcon={<FilterListIcon />}
                  onClick={clearAllFilters}
                  variant="outlined"
                  color="secondary"
                  size="small"
                >
                  Clear All
                </Button>
              )}
            </Box>
          </Grid>
        )}
      </Grid>

      {/* Advanced Filters */}
      <Collapse in={showAdvancedFilters || compactMode}>
        <Box sx={{ mt: 2, p: 2, border: '1px solid #e0e0e0', borderRadius: 1, backgroundColor: '#fafafa' }}>
          <Typography variant="subtitle2" gutterBottom>
            Advanced Filters
          </Typography>
          <Divider sx={{ mb: 2 }} />

          <Grid container spacing={2}>
            {/* Tags Filter */}
            <Grid item xs={12} md={6}>
              <Autocomplete
                multiple
                options={filteredTagOptions}
                value={filters.tags || []}
                onChange={(event, newValue) => handleTagChange('tags', newValue)}
                renderInput={(params) => (
                  <TextField
                    {...params}
                    label="Any of these tags (OR)"
                    placeholder="Add tags..."
                  />
                )}
                renderTags={(value, getTagProps) =>
                  value.map((option, index) => (
                    <Chip
                      variant="outlined"
                      label={option}
                      {...getTagProps({ index })}
                      sx={{ m: 0.2 }}
                    />
                  ))
                }
              />
            </Grid>

            {/* All Tags Filter */}
            <Grid item xs={12} md={6}>
              <Autocomplete
                multiple
                options={filteredTagOptions.filter(tag => !(filters.tags || []).includes(tag))}
                value={filters.allTags || []}
                onChange={(event, newValue) => handleTagChange('allTags', newValue)}
                renderInput={(params) => (
                  <TextField
                    {...params}
                    label="All of these tags (AND)"
                    placeholder="Add tags..."
                  />
                )}
                renderTags={(value, getTagProps) =>
                  value.map((option, index) => (
                    <Chip
                      variant="filled"
                      color="primary"
                      label={option}
                      {...getTagProps({ index })}
                      sx={{ m: 0.2 }}
                    />
                  ))
                }
              />
            </Grid>

            {/* Exclude Tags Filter */}
            <Grid item xs={12} md={6}>
              <Autocomplete
                multiple
                options={filteredTagOptions.filter(tag =>
                  !(filters.tags || []).includes(tag) &&
                  !(filters.allTags || []).includes(tag)
                )}
                value={filters.excludeTags || []}
                onChange={(event, newValue) => handleTagChange('excludeTags', newValue)}
                renderInput={(params) => (
                  <TextField
                    {...params}
                    label="Exclude these tags"
                    placeholder="Add tags to exclude..."
                  />
                )}
                renderTags={(value, getTagProps) =>
                  value.map((option, index) => (
                    <Chip
                      variant="outlined"
                      color="secondary"
                      label={option}
                      {...getTagProps({ index })}
                      sx={{ m: 0.2 }}
                    />
                  ))
                }
              />
            </Grid>

            {/* Priority Range */}
            <Grid item xs={12} md={6}>
              <Box sx={{ mb: 1 }}>
                <Typography variant="body2">Priority Range</Typography>
              </Box>
              <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
                <FormControl size="small" sx={{ minWidth: 120 }}>
                  <InputLabel>Min Priority</InputLabel>
                  <Select
                    value={filters.priorityMin ?? ''}
                    onChange={(e) => handleFilterChange('priorityMin', e.target.value === '' ? undefined : Number(e.target.value))}
                    label="Min Priority"
                  >
                    <MenuItem value="">Any</MenuItem>
                    {priorityOptions.map((option) => (
                      <MenuItem key={`min-${option.value}`} value={option.value}>
                        {option.label}
                      </MenuItem>
                    ))}
                  </Select>
                </FormControl>

                <Typography variant="body2">to</Typography>

                <FormControl size="small" sx={{ minWidth: 120 }}>
                  <InputLabel>Max Priority</InputLabel>
                  <Select
                    value={filters.priorityMax ?? ''}
                    onChange={(e) => handleFilterChange('priorityMax', e.target.value === '' ? undefined : Number(e.target.value))}
                    label="Max Priority"
                  >
                    <MenuItem value="">Any</MenuItem>
                    {priorityOptions.map((option) => (
                      <MenuItem key={`max-${option.value}`} value={option.value}>
                        {option.label}
                      </MenuItem>
                    ))}
                  </Select>
                </FormControl>
              </Box>
            </Grid>

            {/* Due Date Range */}
            <Grid item xs={12} md={6}>
              <LocalizationProvider dateAdapter={AdapterDayjs}>
                <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
                  <DatePicker
                    label="Due After"
                    value={filters.dueAfter}
                    onChange={(newValue) => handleDateChange('dueAfter', newValue)}
                    renderInput={(params) => <TextField {...params} size="small" />}
                  />
                  <Typography variant="body2">to</Typography>
                  <DatePicker
                    label="Due Before"
                    value={filters.dueBefore}
                    onChange={(newValue) => handleDateChange('dueBefore', newValue)}
                    renderInput={(params) => <TextField {...params} size="small" />}
                  />
                </Box>
              </LocalizationProvider>
            </Grid>

            {/* Completion Status */}
            <Grid item xs={12} md={6}>
              <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
                <FormControlLabel
                  control={
                    <Checkbox
                      checked={filters.completed === true}
                      onChange={(e) => handleFilterChange('completed', e.target.checked ? true : null)}
                      color="primary"
                    />
                  }
                  label="Completed"
                />
                <FormControlLabel
                  control={
                    <Checkbox
                      checked={filters.completed === false}
                      onChange={(e) => handleFilterChange('completed', e.target.checked ? false : null)}
                      color="primary"
                    />
                  }
                  label="Incomplete"
                />
                {filters.completed !== undefined && (
                  <Button
                    onClick={() => handleFilterChange('completed', null)}
                    size="small"
                    color="secondary"
                  >
                    Clear
                  </Button>
                )}
              </Box>
            </Grid>

            {/* Created Date Range */}
            <Grid item xs={12} md={6}>
              <LocalizationProvider dateAdapter={AdapterDayjs}>
                <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
                  <DatePicker
                    label="Created After"
                    value={filters.createdAfter}
                    onChange={(newValue) => handleDateChange('createdAfter', newValue)}
                    renderInput={(params) => <TextField {...params} size="small" />}
                  />
                  <Typography variant="body2">to</Typography>
                  <DatePicker
                    label="Created Before"
                    value={filters.createdBefore}
                    onChange={(newValue) => handleDateChange('createdBefore', newValue)}
                    renderInput={(params) => <TextField {...params} size="small" />}
                  />
                </Box>
              </LocalizationProvider>
            </Grid>

            {/* Updated Date Range */}
            <Grid item xs={12} md={6}>
              <LocalizationProvider dateAdapter={AdapterDayjs}>
                <Box sx={{ display: 'flex', alignItems: 'center', gap: 2 }}>
                  <DatePicker
                    label="Updated After"
                    value={filters.updatedAfter}
                    onChange={(newValue) => handleDateChange('updatedAfter', newValue)}
                    renderInput={(params) => <TextField {...params} size="small" />}
                  />
                  <Typography variant="body2">to</Typography>
                  <DatePicker
                    label="Updated Before"
                    value={filters.updatedBefore}
                    onChange={(newValue) => handleDateChange('updatedBefore', newValue)}
                    renderInput={(params) => <TextField {...params} size="small" />}
                  />
                </Box>
              </LocalizationProvider>
            </Grid>
          </Grid>

          {/* Action Buttons */}
          {!compactMode && (
            <Box sx={{ mt: 2, display: 'flex', justifyContent: 'flex-end', gap: 1 }}>
              <Button onClick={clearAllFilters} color="secondary">
                Clear All Filters
              </Button>
              <Button
                onClick={() => setShowAdvancedFilters(false)}
                variant="contained"
                color="primary"
              >
                Apply Filters
              </Button>
            </Box>
          )}
        </Box>
      </Collapse>
    </Box>
  );
};

export default SearchAndFilter;