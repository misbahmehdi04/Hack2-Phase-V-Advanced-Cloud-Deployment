import React, { useState, useEffect, useCallback } from 'react';
import {
  Box,
  Paper,
  Typography,
  List,
  ListItem,
  ListItemText,
  ListItemAvatar,
  Avatar,
  IconButton,
  Badge,
  Tabs,
  Tab,
  Chip,
  Divider,
  Button,
  Dialog,
  DialogTitle,
  DialogContent,
  DialogActions,
  CircularProgress,
  Alert,
  Menu,
  MenuItem,
  FormControlLabel,
  Switch,
  Drawer,
  AppBar,
  Toolbar,
  Tooltip
} from '@mui/material';
import {
  Notifications as NotificationsIcon,
  Markunread as UnreadIcon,
  Check as ReadIcon,
  Delete as DeleteIcon,
  Settings as SettingsIcon,
  Close as CloseIcon,
  FilterList as FilterIcon,
  Search as SearchIcon,
  MoreVert as MoreIcon
} from '@mui/icons-material';
import { format, isToday, isYesterday, isThisWeek, isThisMonth } from 'date-fns';
import { useWebSocketNotifications } from '../../services/websocket-service';
import { Notification } from '../../types/notification';

interface NotificationCenterProps {
  userId: string;
  onNotificationClick?: (notification: Notification) => void;
  maxNotifications?: number;
}

const NotificationCenter: React.FC<NotificationCenterProps> = ({
  userId,
  onNotificationClick,
  maxNotifications = 50
}) => {
  const [activeTab, setActiveTab] = useState(0);
  const [anchorEl, setAnchorEl] = useState<null | HTMLElement>(null);
  const [selectedNotification, setSelectedNotification] = useState<Notification | null>(null);
  const [isDetailOpen, setIsDetailOpen] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [filters, setFilters] = useState({
    unreadOnly: false,
    notificationType: '',
    dateRange: ''
  });
  const [searchQuery, setSearchQuery] = useState('');

  // Use the WebSocket notification service
  const {
    notifications,
    isConnected,
    connect,
    disconnect,
    subscribeToUserNotifications,
    markNotificationAsRead,
    unreadCount
  } = useWebSocketNotifications({
    url: process.env.NEXT_PUBLIC_WEBSOCKET_URL || 'ws://localhost:8000/ws',
    reconnectInterval: 5000,
    maxReconnectAttempts: 10,
    heartbeatInterval: 30000
  });

  // Connect to WebSocket on mount
  useEffect(() => {
    if (userId) {
      const initializeConnection = async () => {
        try {
          await connect(userId); // Assuming the connect function accepts a user identifier
          await subscribeToUserNotifications(userId);
        } catch (err) {
          setError('Failed to connect to notification service');
          console.error('Notification connection error:', err);
        }
      };

      initializeConnection();

      // Cleanup on unmount
      return () => {
        disconnect();
      };
    }
  }, [userId]);

  // Filter notifications based on current filters and search
  const filteredNotifications = useCallback(() => {
    let filtered = [...notifications];

    // Apply unread filter
    if (filters.unreadOnly) {
      filtered = filtered.filter(n => !n.readAt);
    }

    // Apply type filter
    if (filters.notificationType) {
      filtered = filtered.filter(n => n.type === filters.notificationType);
    }

    // Apply date range filter
    if (filters.dateRange) {
      const now = new Date();
      let startDate = new Date();

      switch (filters.dateRange) {
        case 'today':
          startDate = new Date(now.getFullYear(), now.getMonth(), now.getDate());
          break;
        case 'yesterday':
          startDate = new Date(now.getFullYear(), now.getMonth(), now.getDate() - 1);
          break;
        case 'this-week':
          startDate = new Date(now);
          startDate.setDate(now.getDate() - now.getDay()); // Start of week (Sunday)
          break;
        case 'this-month':
          startDate = new Date(now.getFullYear(), now.getMonth(), 1);
          break;
        default:
          break;
      }

      filtered = filtered.filter(n => new Date(n.createdAt) >= startDate);
    }

    // Apply search filter
    if (searchQuery) {
      const query = searchQuery.toLowerCase();
      filtered = filtered.filter(n =>
        n.title.toLowerCase().includes(query) ||
        (n.message && n.message.toLowerCase().includes(query)) ||
        (n.data && JSON.stringify(n.data).toLowerCase().includes(query))
      );
    }

    // Sort by creation date (newest first)
    filtered.sort((a, b) => new Date(b.createdAt).getTime() - new Date(a.createdAt).getTime());

    return filtered.slice(0, maxNotifications);
  }, [notifications, filters, searchQuery, maxNotifications]);

  const handleTabChange = (event: React.SyntheticEvent, newValue: number) => {
    setActiveTab(newValue);
  };

  const handleFilterMenuOpen = (event: React.MouseEvent<HTMLElement>) => {
    setAnchorEl(event.currentTarget);
  };

  const handleFilterMenuClose = () => {
    setAnchorEl(null);
  };

  const handleApplyFilter = (filterType: string, value: string | boolean) => {
    setFilters(prev => ({
      ...prev,
      [filterType]: value
    }));
    handleFilterMenuClose();
  };

  const handleMarkAsRead = (notification: Notification) => {
    markNotificationAsRead(notification.id);
    if (onNotificationClick) {
      onNotificationClick(notification);
    }
  };

  const handleNotificationClick = (notification: Notification) => {
    handleMarkAsRead(notification);
    setSelectedNotification(notification);
    setIsDetailOpen(true);
  };

  const handleDetailClose = () => {
    setIsDetailOpen(false);
    setSelectedNotification(null);
  };

  const getNotificationIcon = (type: string) => {
    switch (type) {
      case 'reminder':
        return <NotificationsIcon color="primary" />;
      case 'task_update':
        return <NotificationsIcon color="info" />;
      case 'task_completion':
        return <CheckIcon color="success" />;
      case 'system_alert':
        return <NotificationsIcon color="warning" />;
      case 'task_overdue':
        return <NotificationsIcon color="error" />;
      default:
        return <NotificationsIcon />;
    }
  };

  const getNotificationColor = (type: string) => {
    switch (type) {
      case 'reminder':
        return '#1976d2'; // Blue
      case 'task_update':
        return '#3d5afe'; // Indigo
      case 'task_completion':
        return '#388e3c'; // Green
      case 'system_alert':
        return '#ffa000'; // Amber
      case 'task_overdue':
        return '#d32f2f'; // Red
      default:
        return '#757575'; // Gray
    }
  };

  const formatDate = (dateString: string) => {
    const date = new Date(dateString);

    if (isToday(date)) {
      return `Today at ${format(date, 'h:mm a')}`;
    } else if (isYesterday(date)) {
      return `Yesterday at ${format(date, 'h:mm a')}`;
    } else if (isThisWeek(date)) {
      return format(date, 'EEE h:mm a');
    } else if (isThisMonth(date)) {
      return format(date, 'MMM d h:mm a');
    } else {
      return format(date, 'MMM d, yyyy h:mm a');
    }
  };

  const groupedNotifications = filteredNotifications().reduce((acc, notification) => {
    const date = new Date(notification.createdAt);
    const dateKey = format(date, 'yyyy-MM-dd');
    const dateLabel = isToday(date) ? 'Today' :
                     isYesterday(date) ? 'Yesterday' :
                     isThisWeek(date) ? 'This Week' :
                     isThisMonth(date) ? 'This Month' : format(date, 'MMMM yyyy');

    if (!acc[dateLabel]) {
      acc[dateLabel] = [];
    }
    acc[dateLabel].push(notification);
    return acc;
  }, {} as Record<string, Notification[]>);

  const notificationTypes = Array.from(new Set(notifications.map(n => n.type)));

  return (
    <Box sx={{ width: '100%', height: '100%' }}>
      {/* Header */}
      <AppBar position="static" color="default" elevation={0} sx={{ borderBottom: 1, borderColor: 'divider' }}>
        <Toolbar>
          <Badge badgeContent={unreadCount} color="error">
            <NotificationsIcon sx={{ mr: 2 }} />
          </Badge>
          <Typography variant="h6" component="div" sx={{ flexGrow: 1 }}>
            Notifications
          </Typography>
          <Box sx={{ display: 'flex', alignItems: 'center', gap: 1 }}>
            <Tooltip title="Filter notifications">
              <IconButton onClick={handleFilterMenuOpen}>
                <FilterIcon />
              </IconButton>
            </Tooltip>
            <Tooltip title="Search notifications">
              <IconButton>
                <SearchIcon />
              </IconButton>
            </Tooltip>
            <Tooltip title="Notification settings">
              <IconButton>
                <SettingsIcon />
              </IconButton>
            </Tooltip>
          </Box>
        </Toolbar>
      </AppBar>

      {/* Filter Menu */}
      <Menu
        anchorEl={anchorEl}
        open={Boolean(anchorEl)}
        onClose={handleFilterMenuClose}
      >
        <MenuItem>
          <FormControlLabel
            control={
              <Switch
                checked={filters.unreadOnly}
                onChange={(e) => handleApplyFilter('unreadOnly', e.target.checked)}
              />
            }
            label="Unread only"
          />
        </MenuItem>
        <Divider />
        <MenuItem onClick={() => handleApplyFilter('notificationType', '')}>
          All Types
        </MenuItem>
        {notificationTypes.map(type => (
          <MenuItem
            key={type}
            onClick={() => handleApplyFilter('notificationType', type)}
          >
            {type.charAt(0).toUpperCase() + type.slice(1)}
          </MenuItem>
        ))}
        <Divider />
        <MenuItem onClick={() => handleApplyFilter('dateRange', 'today')}>
          Today
        </MenuItem>
        <MenuItem onClick={() => handleApplyFilter('dateRange', 'yesterday')}>
          Yesterday
        </MenuItem>
        <MenuItem onClick={() => handleApplyFilter('dateRange', 'this-week')}>
          This Week
        </MenuItem>
        <MenuItem onClick={() => handleApplyFilter('dateRange', 'this-month')}>
          This Month
        </MenuItem>
      </Menu>

      {/* Tabs */}
      <Tabs
        value={activeTab}
        onChange={handleTabChange}
        variant="fullWidth"
        sx={{ borderBottom: 1, borderColor: 'divider' }}
      >
        <Tab label={`All (${notifications.length})`} />
        <Tab label={`Unread (${unreadCount})`} />
        <Tab label="Today" />
      </Tabs>

      {/* Notification List */}
      <Box sx={{ height: 'calc(100% - 130px)', overflow: 'auto' }}>
        {Object.entries(groupedNotifications).map(([dateLabel, notifications]) => (
          <React.Fragment key={dateLabel}>
            <Box sx={{ px: 2, py: 1, bgcolor: 'grey.50' }}>
              <Typography variant="subtitle2" color="text.secondary">
                {dateLabel}
              </Typography>
            </Box>
            <List>
              {notifications.map((notification) => (
                <ListItem
                  key={notification.id}
                  divider
                  onClick={() => handleNotificationClick(notification)}
                  sx={{
                    cursor: 'pointer',
                    '&:hover': { bgcolor: 'action.hover' },
                    bgcolor: notification.readAt ? 'inherit' : 'action.selected'
                  }}
                >
                  <ListItemAvatar>
                    <Avatar sx={{ bgcolor: getNotificationColor(notification.type) }}>
                      {getNotificationIcon(notification.type)}
                    </Avatar>
                  </ListItemAvatar>
                  <ListItemText
                    primary={
                      <Box sx={{ display: 'flex', justifyContent: 'space-between' }}>
                        <Typography variant="subtitle2">
                          {notification.title}
                        </Typography>
                        {!notification.readAt && (
                          <Chip
                            label="New"
                            size="small"
                            color="primary"
                            variant="outlined"
                            sx={{ height: 20 }}
                          />
                        )}
                      </Box>
                    }
                    secondary={
                      <>
                        <Typography
                          component="span"
                          variant="body2"
                          color="text.primary"
                          sx={{ display: 'inline' }}
                        >
                          {notification.message}
                        </Typography>
                        <br />
                        <Typography variant="caption" color="text.secondary">
                          {formatDate(notification.createdAt)}
                        </Typography>
                      </>
                    }
                  />
                </ListItem>
              ))}
            </List>
          </React.Fragment>
        ))}

        {filteredNotifications().length === 0 && (
          <Box sx={{ textAlign: 'center', p: 4 }}>
            <NotificationsIcon sx={{ fontSize: 60, color: 'action.disabled', mb: 2 }} />
            <Typography variant="h6" color="text.secondary">
              No notifications
            </Typography>
            <Typography variant="body2" color="text.secondary">
              {filters.unreadOnly ? 'All caught up! No unread notifications.' :
               searchQuery ? 'No notifications match your search.' :
               'You\'ll see notifications here when they arrive.'}
            </Typography>
          </Box>
        )}
      </Box>

      {/* Notification Detail Dialog */}
      <Dialog
        open={isDetailOpen}
        onClose={handleDetailClose}
        maxWidth="sm"
        fullWidth
      >
        {selectedNotification && (
          <>
            <DialogTitle>
              <Box sx={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <Typography variant="h6">{selectedNotification.title}</Typography>
                <IconButton onClick={handleDetailClose}>
                  <CloseIcon />
                </IconButton>
              </Box>
            </DialogTitle>
            <DialogContent dividers>
              <Typography gutterBottom variant="body1">
                {selectedNotification.message}
              </Typography>
              {selectedNotification.data && (
                <Box sx={{ mt: 2 }}>
                  <Typography variant="subtitle2" gutterBottom>
                    Additional Information:
                  </Typography>
                  <pre style={{
                    background: '#f5f5f5',
                    padding: '10px',
                    borderRadius: '4px',
                    overflow: 'auto',
                    maxHeight: '200px'
                  }}>
                    {JSON.stringify(selectedNotification.data, null, 2)}
                  </pre>
                </Box>
              )}
            </DialogContent>
            <DialogActions>
              <Button onClick={handleDetailClose}>Close</Button>
              <Button
                variant="contained"
                onClick={() => {
                  // In a real app, this might take the user to the relevant task
                  handleDetailClose();
                }}
              >
                View Details
              </Button>
            </DialogActions>
          </>
        )}
      </Dialog>
    </Box>
  );
};

// Notification Preferences Component
interface NotificationPreferencesProps {
  userId: string;
}

const NotificationPreferences: React.FC<NotificationPreferencesProps> = ({ userId }) => {
  const [preferences, setPreferences] = useState<Record<string, Record<string, boolean>>>({});
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [saveSuccess, setSaveSuccess] = useState(false);

  useEffect(() => {
    // Load user preferences
    const loadPreferences = async () => {
      try {
        setLoading(true);
        // In a real implementation, this would call an API to get user preferences
        // const response = await fetch(`/api/users/${userId}/notification-preferences`);
        // const data = await response.json();
        // setPreferences(data.preferences);

        // For demo purposes, using mock data
        setPreferences({
          reminder: { email: true, push: true, in_app: true, sms: false },
          task_update: { email: false, push: true, in_app: true, sms: false },
          task_completion: { email: false, push: false, in_app: true, sms: false },
          system_alert: { email: true, push: true, in_app: true, sms: true },
          task_overdue: { email: true, push: true, in_app: true, sms: true }
        });
      } catch (error) {
        console.error('Error loading preferences:', error);
      } finally {
        setLoading(false);
      }
    };

    loadPreferences();
  }, [userId]);

  const handlePreferenceChange = (notificationType: string, channel: string) => {
    setPreferences(prev => ({
      ...prev,
      [notificationType]: {
        ...prev[notificationType],
        [channel]: !prev[notificationType][channel]
      }
    }));
  };

  const handleSavePreferences = async () => {
    try {
      setSaving(true);
      // In a real implementation, this would call an API to save preferences
      // await fetch(`/api/users/${userId}/notification-preferences`, {
      //   method: 'PUT',
      //   headers: { 'Content-Type': 'application/json' },
      //   body: JSON.stringify({ preferences })
      // });

      setSaveSuccess(true);
      setTimeout(() => setSaveSuccess(false), 3000);
    } catch (error) {
      console.error('Error saving preferences:', error);
    } finally {
      setSaving(false);
    }
  };

  if (loading) {
    return (
      <Box sx={{ display: 'flex', justifyContent: 'center', p: 4 }}>
        <CircularProgress />
      </Box>
    );
  }

  return (
    <Box sx={{ p: 3 }}>
      <Typography variant="h6" gutterBottom>
        Notification Preferences
      </Typography>
      <Typography variant="body2" color="text.secondary" sx={{ mb: 3 }}>
        Choose how you receive notifications for different events
      </Typography>

      {Object.entries(preferences).map(([notificationType, channels]) => (
        <Paper key={notificationType} sx={{ p: 2, mb: 2 }}>
          <Typography variant="subtitle1" sx={{ mb: 2 }}>
            {notificationType.replace('_', ' ').replace(/\b\w/g, l => l.toUpperCase())}
          </Typography>
          <Box sx={{ display: 'flex', gap: 2 }}>
            {Object.entries(channels).map(([channel, enabled]) => (
              <FormControlLabel
                key={channel}
                control={
                  <Switch
                    checked={enabled}
                    onChange={() => handlePreferenceChange(notificationType, channel)}
                  />
                }
                label={channel.replace('_', ' ').toUpperCase()}
              />
            ))}
          </Box>
        </Paper>
      ))}

      <Box sx={{ display: 'flex', justifyContent: 'flex-end', mt: 3 }}>
        <Button
          variant="contained"
          onClick={handleSavePreferences}
          disabled={saving}
        >
          {saving ? <CircularProgress size={24} /> : 'Save Preferences'}
        </Button>
      </Box>

      {saveSuccess && (
        <Alert severity="success" sx={{ mt: 2 }}>
          Notification preferences saved successfully!
        </Alert>
      )}
    </Box>
  );
};

// Combined Notification Center with Preferences
interface EnhancedNotificationCenterProps {
  userId: string;
  showPreferences?: boolean;
  onNotificationClick?: (notification: Notification) => void;
}

const EnhancedNotificationCenter: React.FC<EnhancedNotificationCenterProps> = ({
  userId,
  showPreferences = false,
  onNotificationClick
}) => {
  const [activeView, setActiveView] = useState<'notifications' | 'preferences'>('notifications');

  if (showPreferences && activeView === 'preferences') {
    return <NotificationPreferences userId={userId} />;
  }

  return (
    <Box sx={{ display: 'flex', height: '600px' }}>
      {showPreferences && (
        <Box sx={{
          width: 200,
          borderRight: 1,
          borderColor: 'divider',
          display: 'flex',
          flexDirection: 'column'
        }}>
          <Button
            variant={activeView === 'notifications' ? 'contained' : 'text'}
            onClick={() => setActiveView('notifications')}
            sx={{ m: 1 }}
          >
            Notifications
          </Button>
          <Button
            variant={activeView === 'preferences' ? 'contained' : 'text'}
            onClick={() => setActiveView('preferences')}
            sx={{ m: 1 }}
          >
            Preferences
          </Button>
        </Box>
      )}
      <Box sx={{ flex: 1 }}>
        <NotificationCenter
          userId={userId}
          onNotificationClick={onNotificationClick}
        />
      </Box>
    </Box>
  );
};

export { NotificationCenter, NotificationPreferences, EnhancedNotificationCenter };
export type { NotificationCenterProps, NotificationPreferencesProps, EnhancedNotificationCenterProps };