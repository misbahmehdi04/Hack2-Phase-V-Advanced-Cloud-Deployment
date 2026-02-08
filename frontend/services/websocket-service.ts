import { EventEmitter } from 'events';
import { Notification } from '../types/notification';

interface WebSocketConfig {
  url: string;
  reconnectInterval?: number;
  maxReconnectAttempts?: number;
  heartbeatInterval?: number;
}

interface WebSocketMessage {
  type: string;
  data: any;
  timestamp: string;
}

class WebSocketService extends EventEmitter {
  private ws: WebSocket | null = null;
  private config: WebSocketConfig;
  private isConnected: boolean = false;
  private reconnectAttempts: number = 0;
  private heartbeatTimer: NodeJS.Timeout | null = null;
  private userToken: string | null = null;

  constructor(config: WebSocketConfig) {
    super();
    this.config = {
      reconnectInterval: 5000,
      maxReconnectAttempts: 10,
      heartbeatInterval: 30000,
      ...config
    };
  }

  /**
   * Connect to the WebSocket server
   */
  connect(token: string): Promise<void> {
    return new Promise((resolve, reject) => {
      if (this.isConnected) {
        console.warn('WebSocket is already connected');
        resolve();
        return;
      }

      this.userToken = token;
      const urlWithToken = `${this.config.url}?token=${encodeURIComponent(token)}`;

      try {
        this.ws = new WebSocket(urlWithToken);

        this.ws.onopen = () => {
          console.log('WebSocket connected');
          this.isConnected = true;
          this.reconnectAttempts = 0;
          this.emit('connected');
          this.startHeartbeat();
          resolve();
        };

        this.ws.onmessage = (event) => {
          try {
            const message: WebSocketMessage = JSON.parse(event.data);
            this.handleMessage(message);
          } catch (error) {
            console.error('Error parsing WebSocket message:', error);
            this.emit('error', { type: 'parse_error', error });
          }
        };

        this.ws.onerror = (error) => {
          console.error('WebSocket error:', error);
          this.emit('error', { type: 'connection_error', error });
        };

        this.ws.onclose = (event) => {
          console.log('WebSocket disconnected:', event.code, event.reason);
          this.isConnected = false;
          this.stopHeartbeat();

          if (event.code !== 1000) { // 1000 means normal closure
            this.attemptReconnect();
          } else {
            this.emit('disconnected');
          }
        };
      } catch (error) {
        console.error('Failed to create WebSocket connection:', error);
        reject(error);
      }
    });
  }

  /**
   * Disconnect from the WebSocket server
   */
  disconnect(): void {
    if (this.heartbeatTimer) {
      clearInterval(this.heartbeatTimer);
      this.heartbeatTimer = null;
    }

    if (this.ws) {
      this.ws.close(1000, 'Client initiated disconnect');
      this.ws = null;
    }

    this.isConnected = false;
    this.userToken = null;
  }

  /**
   * Send a message to the WebSocket server
   */
  send(type: string, data: any): boolean {
    if (!this.isConnected || !this.ws) {
      console.error('WebSocket is not connected');
      return false;
    }

    const message: WebSocketMessage = {
      type,
      data,
      timestamp: new Date().toISOString()
    };

    try {
      this.ws.send(JSON.stringify(message));
      return true;
    } catch (error) {
      console.error('Error sending message:', error);
      return false;
    }
  }

  /**
   * Subscribe to specific notification types
   */
  subscribeToNotifications(notificationTypes: string[]): boolean {
    if (!this.isConnected) {
      console.error('Cannot subscribe: WebSocket not connected');
      return false;
    }

    return this.send('subscribe', {
      channels: notificationTypes.map(type => `notifications.${type}`)
    });
  }

  /**
   * Unsubscribe from specific notification types
   */
  unsubscribeFromNotifications(notificationTypes: string[]): boolean {
    if (!this.isConnected) {
      console.error('Cannot unsubscribe: WebSocket not connected');
      return false;
    }

    return this.send('unsubscribe', {
      channels: notificationTypes.map(type => `notifications.${type}`)
    });
  }

  /**
   * Subscribe to user-specific notifications
   */
  subscribeToUserNotifications(userId: string): boolean {
    if (!this.isConnected) {
      console.error('Cannot subscribe: WebSocket not connected');
      return false;
    }

    return this.send('subscribe', {
      channels: [`user.${userId}`, `user.${userId}.notifications`]
    });
  }

  /**
   * Subscribe to task-specific updates
   */
  subscribeToTaskUpdates(taskId: number): boolean {
    if (!this.isConnected) {
      console.error('Cannot subscribe: WebSocket not connected');
      return false;
    }

    return this.send('subscribe', {
      channels: [`task.${taskId}`, `task.${taskId}.updates`]
    });
  }

  /**
   * Send a heartbeat to keep the connection alive
   */
  private sendHeartbeat(): void {
    if (this.isConnected) {
      this.send('ping', { timestamp: Date.now() });
    }
  }

  /**
   * Start the heartbeat interval
   */
  private startHeartbeat(): void {
    if (this.heartbeatTimer) {
      clearInterval(this.heartbeatTimer);
    }

    this.heartbeatTimer = setInterval(() => {
      this.sendHeartbeat();
    }, this.config.heartbeatInterval);
  }

  /**
   * Stop the heartbeat interval
   */
  private stopHeartbeat(): void {
    if (this.heartbeatTimer) {
      clearInterval(this.heartbeatTimer);
      this.heartbeatTimer = null;
    }
  }

  /**
   * Attempt to reconnect to the WebSocket server
   */
  private attemptReconnect(): void {
    if (this.reconnectAttempts >= this.config.maxReconnectAttempts) {
      console.error('Max reconnection attempts reached');
      this.emit('reconnect_failed');
      return;
    }

    this.reconnectAttempts++;
    console.log(`Attempting to reconnect (${this.reconnectAttempts}/${this.config.maxReconnectAttempts})...`);

    setTimeout(() => {
      if (this.userToken) {
        this.connect(this.userToken)
          .catch(error => {
            console.error('Reconnection failed:', error);
            this.attemptReconnect(); // Try again
          });
      }
    }, this.config.reconnectInterval);
  }

  /**
   * Handle incoming WebSocket messages
   */
  private handleMessage(message: WebSocketMessage): void {
    switch (message.type) {
      case 'notification':
        this.handleNotification(message.data);
        break;

      case 'task_update':
        this.handleTaskUpdate(message.data);
        break;

      case 'ping_response':
        // Heartbeat response - nothing to do
        break;

      case 'subscription_success':
        this.emit('subscription_success', message.data);
        break;

      case 'subscription_error':
        this.emit('subscription_error', message.data);
        break;

      case 'pong':
        // Response to our ping
        break;

      default:
        console.warn('Unknown message type:', message.type);
        this.emit('message', message);
        break;
    }
  }

  /**
   * Handle incoming notification messages
   */
  private handleNotification(notificationData: any): void {
    // Validate notification data structure
    if (!this.isValidNotification(notificationData)) {
      console.error('Invalid notification data received:', notificationData);
      return;
    }

    const notification: Notification = {
      id: notificationData.id,
      userId: notificationData.userId,
      taskId: notificationData.taskId,
      type: notificationData.type,
      title: notificationData.title,
      message: notificationData.message,
      channel: notificationData.channel,
      status: notificationData.status,
      scheduledAt: notificationData.scheduledAt ? new Date(notificationData.scheduledAt) : null,
      sentAt: notificationData.sentAt ? new Date(notificationData.sentAt) : null,
      deliveredAt: notificationData.deliveredAt ? new Date(notificationData.deliveredAt) : null,
      readAt: notificationData.readAt ? new Date(notificationData.readAt) : null,
      createdAt: new Date(notificationData.createdAt),
      updatedAt: new Date(notificationData.updatedAt),
      data: notificationData.data || {}
    };

    // Emit the notification event
    this.emit('notification', notification);

    // Also emit specific notification type events
    this.emit(`notification_${notification.type}`, notification);

    // If this is a task-related notification, emit a task-specific event
    if (notification.taskId) {
      this.emit(`task_notification_${notification.taskId}`, notification);
    }
  }

  /**
   * Handle incoming task update messages
   */
  private handleTaskUpdate(taskUpdateData: any): void {
    this.emit('task_update', taskUpdateData);
  }

  /**
   * Validate notification data structure
   */
  private isValidNotification(data: any): boolean {
    return (
      typeof data === 'object' &&
      typeof data.id !== 'undefined' &&
      typeof data.userId !== 'undefined' &&
      typeof data.type !== 'undefined' &&
      typeof data.title !== 'undefined' &&
      typeof data.message !== 'undefined' &&
      typeof data.channel !== 'undefined' &&
      typeof data.status !== 'undefined' &&
      typeof data.createdAt !== 'undefined'
    );
  }

  /**
   * Check if the WebSocket is currently connected
   */
  isConnected(): boolean {
    return this.isConnected;
  }

  /**
   * Get connection status
   */
  getConnectionStatus(): { isConnected: boolean; reconnectAttempts: number } {
    return {
      isConnected: this.isConnected,
      reconnectAttempts: this.reconnectAttempts
    };
  }
}

// Singleton instance
let webSocketService: WebSocketService | null = null;

/**
 * Get or create the singleton WebSocket service instance
 */
function getWebSocketService(config?: WebSocketConfig): WebSocketService {
  if (!webSocketService) {
    if (!config) {
      throw new Error('WebSocket configuration required for first initialization');
    }
    webSocketService = new WebSocketService(config);
  }
  return webSocketService;
}

/**
 * Initialize the WebSocket service with configuration
 */
function initializeWebSocketService(config: WebSocketConfig): WebSocketService {
  webSocketService = new WebSocketService(config);
  return webSocketService;
}

/**
 * Get the current WebSocket service instance (throws if not initialized)
 */
function getActiveWebSocketService(): WebSocketService {
  if (!webSocketService) {
    throw new Error('WebSocket service not initialized. Call initializeWebSocketService first.');
  }
  return webSocketService;
}

// React hook for using WebSocket service in components
import { useState, useEffect, useCallback } from 'react';

interface UseWebSocketNotificationsReturn {
  notifications: Notification[];
  isConnected: boolean;
  connect: (token: string) => Promise<void>;
  disconnect: () => void;
  subscribeToUserNotifications: (userId: string) => boolean;
  subscribeToTaskUpdates: (taskId: number) => boolean;
  markNotificationAsRead: (notificationId: number) => void;
  unreadCount: number;
}

/**
 * React hook for managing WebSocket notifications
 */
function useWebSocketNotifications(
  wsConfig: WebSocketConfig
): UseWebSocketNotificationsReturn {
  const [notifications, setNotifications] = useState<Notification[]>([]);
  const [isConnected, setIsConnected] = useState<boolean>(false);

  const webSocketService = useMemo(() => {
    return getWebSocketService(wsConfig);
  }, []);

  useEffect(() => {
    // Handle connection events
    const handleConnect = () => setIsConnected(true);
    const handleDisconnect = () => setIsConnected(false);

    // Handle incoming notifications
    const handleNotification = (notification: Notification) => {
      setNotifications(prev => [notification, ...prev]); // Add to beginning of list
    };

    // Subscribe to events
    webSocketService.on('connected', handleConnect);
    webSocketService.on('disconnected', handleDisconnect);
    webSocketService.on('notification', handleNotification);

    // Cleanup on unmount
    return () => {
      webSocketService.off('connected', handleConnect);
      webSocketService.off('disconnected', handleDisconnect);
      webSocketService.off('notification', handleNotification);
    };
  }, []);

  const connect = useCallback(async (token: string) => {
    try {
      await webSocketService.connect(token);
    } catch (error) {
      console.error('Failed to connect to WebSocket:', error);
      throw error;
    }
  }, []);

  const disconnect = useCallback(() => {
    webSocketService.disconnect();
  }, []);

  const subscribeToUserNotifications = useCallback((userId: string) => {
    return webSocketService.subscribeToUserNotifications(userId);
  }, []);

  const subscribeToTaskUpdates = useCallback((taskId: number) => {
    return webSocketService.subscribeToTaskUpdates(taskId);
  }, []);

  const markNotificationAsRead = useCallback((notificationId: number) => {
    // Update the notification status locally
    setNotifications(prev =>
      prev.map(notif =>
        notif.id === notificationId
          ? { ...notif, readAt: new Date(), status: 'read' }
          : notif
      )
    );

    // Send acknowledgment to server
    webSocketService.send('notification_ack', {
      notificationId,
      action: 'mark_read'
    });
  }, []);

  const unreadCount = useMemo(() => {
    return notifications.filter(n => !n.readAt).length;
  }, [notifications]);

  return {
    notifications,
    isConnected,
    connect,
    disconnect,
    subscribeToUserNotifications,
    subscribeToTaskUpdates,
    markNotificationAsRead,
    unreadCount
  };
}

// Higher-order component for WebSocket notifications
import React from 'react';

interface WithWebSocketNotificationsProps {
  webSocketNotifications: UseWebSocketNotificationsReturn;
}

/**
 * Higher-order component that provides WebSocket notifications to wrapped component
 */
function withWebSocketNotifications<T extends WithWebSocketNotificationsProps>(
  WrappedComponent: React.ComponentType<T>
): React.FC<Omit<T, 'webSocketNotifications'>> {
  return function WithWebSocketNotifications(props: Omit<T, 'webSocketNotifications'>) {
    const wsConfig = {
      url: process.env.NEXT_PUBLIC_WEBSOCKET_URL || 'ws://localhost:8000/ws',
      reconnectInterval: 5000,
      maxReconnectAttempts: 10,
      heartbeatInterval: 30000
    };

    const webSocketNotifications = useWebSocketNotifications(wsConfig);

    return React.createElement(WrappedComponent, {
      ...props as T,
      webSocketNotifications
    });
  };
}

// Context for WebSocket notifications
import { createContext, useContext } from 'react';

const WebSocketNotificationsContext = createContext<UseWebSocketNotificationsReturn | null>(null);

/**
 * Provider component for WebSocket notifications context
 */
interface WebSocketNotificationsProviderProps {
  children: React.ReactNode;
  wsConfig?: WebSocketConfig;
}

const WebSocketNotificationsProvider: React.FC<WebSocketNotificationsProviderProps> = ({
  children,
  wsConfig
}) => {
  const defaultWsConfig = {
    url: process.env.NEXT_PUBLIC_WEBSOCKET_URL || 'ws://localhost:8000/ws',
    reconnectInterval: 5000,
    maxReconnectAttempts: 10,
    heartbeatInterval: 30000,
    ...wsConfig
  };

  const webSocketNotifications = useWebSocketNotifications(defaultWsConfig);

  return (
    <WebSocketNotificationsContext.Provider value={webSocketNotifications}>
      {children}
    </WebSocketNotificationsContext.Provider>
  );
};

/**
 * Hook to use WebSocket notifications context
 */
function useWebSocketNotificationsContext(): UseWebSocketNotificationsReturn {
  const context = useContext(WebSocketNotificationsContext);
  if (!context) {
    throw new Error('useWebSocketNotificationsContext must be used within WebSocketNotificationsProvider');
  }
  return context;
}

// Export everything
export {
  WebSocketService,
  getWebSocketService,
  initializeWebSocketService,
  getActiveWebSocketService,
  useWebSocketNotifications,
  withWebSocketNotifications,
  WebSocketNotificationsProvider,
  useWebSocketNotificationsContext,
  type WebSocketConfig,
  type WebSocketMessage,
  type UseWebSocketNotificationsReturn
};

// Export types separately for convenience
export type {
  Notification as WebSocketNotification
};