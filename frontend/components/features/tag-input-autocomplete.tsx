import React, { useState, useEffect, useRef } from 'react';
import {
  Autocomplete,
  Chip,
  TextField,
  Box,
  Typography,
  Paper,
  Popper,
  Fade,
  ClickAwayListener
} from '@mui/material';
import { Tag } from '../../types/tag'; // Assuming you have a Tag type defined

interface TagInputAutocompleteProps {
  selectedTags: Tag[];
  onTagsChange: (tags: Tag[]) => void;
  allTags: Tag[]; // All available tags for autocomplete
  label?: string;
  placeholder?: string;
  disabled?: boolean;
  maxTags?: number; // Maximum number of tags allowed
  allowCustomTags?: boolean; // Whether to allow creating new tags
  size?: 'small' | 'medium';
  fullWidth?: boolean;
}

const TagInputAutocomplete: React.FC<TagInputAutocompleteProps> = ({
  selectedTags,
  onTagsChange,
  allTags,
  label = "Tags",
  placeholder = "Select or create tags...",
  disabled = false,
  maxTags = 10,
  allowCustomTags = true,
  size = 'medium',
  fullWidth = true
}) => {
  const [inputValue, setInputValue] = useState('');
  const [open, setOpen] = useState(false);
  const [focusedTagIndex, setFocusedTagIndex] = useState<number | null>(null);
  const tagChipsRef = useRef<HTMLDivElement>(null);

  // Filter available tags based on input
  const filteredOptions = allTags.filter(tag =>
    tag.name.toLowerCase().includes(inputValue.toLowerCase()) &&
    !selectedTags.some(selected => selected.id === tag.id)
  );

  // If allowing custom tags, add the option to create a new tag
  const options = [...filteredOptions];
  if (
    allowCustomTags &&
    inputValue.trim() &&
    !allTags.some(tag => tag.name.toLowerCase() === inputValue.toLowerCase()) &&
    !selectedTags.some(tag => tag.name.toLowerCase() === inputValue.toLowerCase())
  ) {
    options.unshift({
      id: `new-${inputValue}`,
      name: inputValue,
      color: '#9e9e9e', // Default color for new tags
      description: 'New tag',
      userId: 'current-user', // This would be replaced with actual user ID
      createdAt: new Date().toISOString(),
      updatedAt: new Date().toISOString(),
      isActive: true
    });
  }

  // Handle tag selection
  const handleTagChange = (event: any, newSelectedTags: Tag[]) => {
    // Limit the number of tags if maxTags is set
    if (maxTags && newSelectedTags.length > maxTags) {
      return;
    }
    onTagsChange(newSelectedTags);
  };

  // Handle input value change
  const handleInputChange = (event: any, newInputValue: string) => {
    setInputValue(newInputValue);
  };

  // Handle key down for tag navigation
  const handleKeyDown = (event: React.KeyboardEvent) => {
    if (selectedTags.length === 0) return;

    switch (event.key) {
      case 'Backspace':
        if (inputValue === '' && focusedTagIndex === null) {
          // Focus on the last tag
          setFocusedTagIndex(selectedTags.length - 1);
        } else if (focusedTagIndex !== null) {
          // Remove the focused tag
          const newSelectedTags = [...selectedTags];
          newSelectedTags.splice(focusedTagIndex, 1);
          onTagsChange(newSelectedTags);
          setFocusedTagIndex(focusedTagIndex > 0 ? focusedTagIndex - 1 : null);
        }
        break;

      case 'ArrowLeft':
        if (focusedTagIndex === null && inputValue === '') {
          setFocusedTagIndex(selectedTags.length - 1);
        } else if (focusedTagIndex !== null && focusedTagIndex > 0) {
          setFocusedTagIndex(focusedTagIndex - 1);
        }
        break;

      case 'ArrowRight':
        if (focusedTagIndex !== null && focusedTagIndex < selectedTags.length - 1) {
          setFocusedTagIndex(focusedTagIndex + 1);
        } else {
          setFocusedTagIndex(null);
        }
        break;

      case 'Escape':
        setFocusedTagIndex(null);
        break;

      default:
        setFocusedTagIndex(null);
    }
  };

  // Handle click away to remove focus from tags
  const handleClickAway = () => {
    setFocusedTagIndex(null);
  };

  // Custom option renderer
  const renderOption = (props: any, option: Tag) => {
    const isNewTag = option.id.toString().startsWith('new-');

    return (
      <li {...props}>
        <Box sx={{ display: 'flex', alignItems: 'center', width: '100%' }}>
          <Box
            sx={{
              width: 12,
              height: 12,
              borderRadius: '50%',
              backgroundColor: option.color || '#9e9e9e',
              mr: 1
            }}
          />
          <Box sx={{ flex: 1 }}>
            <Typography variant="body2">
              {isNewTag ? `Create new: ${option.name}` : option.name}
            </Typography>
            {option.description && (
              <Typography variant="caption" color="text.secondary">
                {option.description}
              </Typography>
            )}
          </Box>
        </Box>
      </li>
    );
  };

  // Custom tag renderer
  const renderTag = (tag: Tag, getTagProps: any) => {
    const tagIndex = selectedTags.findIndex(t => t.id === tag.id);
    const isFocused = focusedTagIndex === tagIndex;

    return (
      <Chip
        key={tag.id}
        label={tag.name}
        {...getTagProps({ index: tagIndex })}
        sx={{
          backgroundColor: tag.color || '#e0e0e0',
          color: '#fff',
          fontWeight: 500,
          border: isFocused ? '2px solid #1976d2' : 'none',
          '&:focus': {
            outline: '2px solid #1976d2',
          },
          maxWidth: '150px',
          overflow: 'hidden',
          textOverflow: 'ellipsis',
          whiteSpace: 'nowrap'
        }}
      />
    );
  };

  // Custom input renderer
  const renderInput = (params: any) => (
    <TextField
      {...params}
      label={label}
      placeholder={selectedTags.length === 0 ? placeholder : ''}
      variant="outlined"
      size={size}
      onKeyDown={handleKeyDown}
      inputProps={{
        ...params.inputProps,
        disabled: disabled || (maxTags && selectedTags.length >= maxTags)
      }}
      InputProps={{
        ...params.InputProps,
        endAdornment: (
          <>
            {params.InputProps.endAdornment}
            {maxTags && (
              <Typography
                variant="caption"
                color="text.secondary"
                sx={{ ml: 1 }}
              >
                {selectedTags.length}/{maxTags}
              </Typography>
            )}
          </>
        )
      }}
    />
  );

  return (
    <ClickAwayListener onClickAway={handleClickAway}>
      <Box sx={{ width: fullWidth ? '100%' : 'auto' }}>
        <Autocomplete
          multiple
          freeSolo={allowCustomTags}
          options={options}
          value={selectedTags}
          inputValue={inputValue}
          onInputChange={handleInputChange}
          onChange={handleTagChange}
          open={open}
          onOpen={() => setOpen(true)}
          onClose={() => setOpen(false)}
          isOptionEqualToValue={(option, value) => option.id === value.id}
          getOptionLabel={(option) => option.name}
          renderOption={renderOption}
          renderTags={renderTag}
          renderInput={renderInput}
          disabled={disabled || (maxTags && selectedTags.length >= maxTags)}
          PaperComponent={({ children }) => (
            <Paper sx={{ mt: 1 }}>
              <Typography
                variant="caption"
                sx={{ p: 1, display: 'block', bgcolor: '#f5f5f5' }}
              >
                {selectedTags.length} of {maxTags} tags selected
              </Typography>
              {children}
            </Paper>
          )}
          PopperComponent={({ children, ...params }) => (
            <Popper {...params} transition>
              {({ TransitionProps }) => (
                <Fade {...TransitionProps} timeout={350}>
                  <Paper>
                    {children}
                  </Paper>
                </Fade>
              )}
            </Popper>
          )}
          filterOptions={(options, state) => options} // Custom filtering is done above
          sx={{
            '& .MuiAutocomplete-inputRoot': {
              display: 'flex',
              flexWrap: 'wrap',
              gap: 0.5,
              pt: 0.5,
              pb: 0.5
            }
          }}
        />

        {maxTags && selectedTags.length >= maxTags && (
          <Typography variant="caption" color="warning.main" sx={{ mt: 0.5, display: 'block' }}>
            Maximum {maxTags} tags allowed
          </Typography>
        )}
      </Box>
    </ClickAwayListener>
  );
};

export default TagInputAutocomplete;