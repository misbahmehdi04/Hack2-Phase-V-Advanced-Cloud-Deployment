import React, { useState, useRef, useEffect } from 'react';
import { Tag } from '../../../types/task'; // Update path to match our types

interface TagInputAutocompleteProps {
  selectedTags: Tag[];
  onTagsChange: (tags: Tag[]) => void;
  allTags: Tag[];
  placeholder?: string;
  maxTags?: number;
  allowCustomTags?: boolean;
  size?: 'small' | 'medium';
}

const TagInputAutocomplete: React.FC<TagInputAutocompleteProps> = ({
  selectedTags,
  onTagsChange,
  allTags,
  placeholder = "Add tags...",
  maxTags = 10,
  allowCustomTags = true,
  size = 'medium'
}) => {
  const [inputValue, setInputValue] = useState('');
  const [filteredTags, setFilteredTags] = useState<Tag[]>([]);
  const [showDropdown, setShowDropdown] = useState(false);
  const [activeIndex, setActiveIndex] = useState(-1);
  const inputRef = useRef<HTMLInputElement>(null);
  const dropdownRef = useRef<HTMLDivElement>(null);

  // Filter tags based on input
  useEffect(() => {
    if (inputValue.trim()) {
      const filtered = allTags.filter(tag =>
        tag.name.toLowerCase().includes(inputValue.toLowerCase()) &&
        !selectedTags.some(selected => selected.name === tag.name)
      );

      if (allowCustomTags && !allTags.some(tag => tag.name.toLowerCase() === inputValue.toLowerCase())) {
        const customTag: Tag = {
          id: `custom-${inputValue}`,
          name: inputValue,
          color: '#9e9e9e',
          description: 'New tag',
          userId: 'current-user',
          createdAt: new Date().toISOString(),
          updatedAt: new Date().toISOString(),
          isActive: true
        };
        setFilteredTags([customTag, ...filtered]);
      } else {
        setFilteredTags(filtered);
      }
    } else {
      setFilteredTags(allTags.filter(tag =>
        !selectedTags.some(selected => selected.name === tag.name)
      ));
    }
  }, [inputValue, selectedTags, allTags, allowCustomTags]);

  const handleInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    setInputValue(e.target.value);
    setShowDropdown(true);
    setActiveIndex(-1);
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === 'Enter' && inputValue.trim()) {
      e.preventDefault();
      addTag(inputValue.trim());
    } else if (e.key === 'Backspace' && !inputValue && selectedTags.length > 0) {
      // Remove last tag when backspace pressed on empty input
      removeTag(selectedTags[selectedTags.length - 1].id);
    } else if (e.key === 'ArrowDown') {
      e.preventDefault();
      setActiveIndex(prev => Math.min(prev + 1, filteredTags.length - 1));
    } else if (e.key === 'ArrowUp') {
      e.preventDefault();
      setActiveIndex(prev => Math.max(prev - 1, -1));
    } else if (e.key === 'Escape') {
      setShowDropdown(false);
    }
  };

  const addTag = (tagName: string) => {
    const existingTag = allTags.find(tag => tag.name.toLowerCase() === tagName.toLowerCase());

    if (existingTag) {
      // Add existing tag
      if (!selectedTags.some(tag => tag.id === existingTag.id)) {
        onTagsChange([...selectedTags, existingTag]);
      }
    } else if (allowCustomTags) {
      // Create new tag
      const newTag: Tag = {
        id: `custom-${Date.now()}`,
        name: tagName,
        color: '#9e9e9e',
        description: 'New tag',
        userId: 'current-user',
        createdAt: new Date().toISOString(),
        updatedAt: new Date().toISOString(),
        isActive: true
      };
      onTagsChange([...selectedTags, newTag]);
    }

    setInputValue('');
    setShowDropdown(false);
  };

  const removeTag = (tagId: string) => {
    onTagsChange(selectedTags.filter(tag => tag.id !== tagId));
  };

  const selectTag = (tag: Tag) => {
    onTagsChange([...selectedTags, tag]);
    setInputValue('');
    setShowDropdown(false);
  };

  const handleClickOutside = (e: MouseEvent) => {
    if (dropdownRef.current && !dropdownRef.current.contains(e.target as Node) &&
        inputRef.current && !inputRef.current.contains(e.target as Node)) {
      setShowDropdown(false);
    }
  };

  useEffect(() => {
    document.addEventListener('mousedown', handleClickOutside);
    return () => {
      document.removeEventListener('mousedown', handleClickOutside);
    };
  }, []);

  return (
    <div className="w-full">
      <label className={`block text-sm font-medium mb-2 ${
        size === 'small' ? 'text-xs' : 'text-sm'
      }`}>
        Tags
      </label>

      <div className="relative">
        <div
          className={`flex flex-wrap items-center gap-2 min-h-12 p-2 border rounded-lg ${
            size === 'small' ? 'text-sm' : 'text-base'
          } border-slate-700 bg-slate-800 focus-within:border-indigo-500 transition-colors`}
        >
          {selectedTags.map((tag, index) => (
            <span
              key={tag.id}
              className="inline-flex items-center px-2 py-1 rounded-full text-xs font-medium"
              style={{
                backgroundColor: `${tag.color}20`,
                color: tag.color,
                border: `1px solid ${tag.color}40`
              }}
            >
              {tag.name}
              <button
                type="button"
                onClick={() => removeTag(tag.id)}
                className="ml-1 text-xs text-current hover:text-white"
              >
                ×
              </button>
            </span>
          ))}

          <input
            ref={inputRef}
            type="text"
            value={inputValue}
            onChange={handleInputChange}
            onKeyDown={handleKeyDown}
            placeholder={selectedTags.length === 0 ? placeholder : ""}
            className={`flex-1 min-w-[120px] bg-transparent border-none outline-none ${
              size === 'small' ? 'text-sm' : 'text-base'
            } placeholder-slate-500 text-slate-100`}
            disabled={maxTags && selectedTags.length >= maxTags}
          />

          {maxTags && (
            <span className="text-xs text-slate-400">
              {selectedTags.length}/{maxTags}
            </span>
          )}
        </div>

        {showDropdown && filteredTags.length > 0 && (
          <div
            ref={dropdownRef}
            className="absolute z-10 mt-1 w-full bg-slate-800 border border-slate-700 rounded-lg shadow-lg max-h-60 overflow-y-auto"
          >
            {filteredTags.map((tag, index) => (
              <div
                key={tag.id}
                className={`p-3 cursor-pointer hover:bg-slate-700 ${
                  index === activeIndex ? 'bg-slate-700' : ''
                }`}
                onClick={() => selectTag(tag)}
              >
                <div className="flex items-center">
                  <span
                    className="w-3 h-3 rounded-full mr-2"
                    style={{ backgroundColor: tag.color }}
                  ></span>
                  <span className="text-slate-100">{tag.name}</span>
                  {tag.id.startsWith('custom-') && (
                    <span className="ml-2 text-xs text-slate-400">(new)</span>
                  )}
                </div>
                {tag.description && (
                  <div className="text-xs text-slate-400 mt-1 ml-5">
                    {tag.description}
                  </div>
                )}
              </div>
            ))}
          </div>
        )}
      </div>

      {maxTags && selectedTags.length >= maxTags && (
        <p className="text-xs text-yellow-500 mt-1">
          Maximum {maxTags} tags allowed
        </p>
      )}
    </div>
  );
};

export default TagInputAutocomplete;