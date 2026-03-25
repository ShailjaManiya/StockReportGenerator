const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

interface WebSocketMessage {
  action: 'subscribe' | 'unsubscribe' | 'ping';
  document_ids?: string[];
}

interface DocumentStatusHandler {
  [documentId: string]: (data: any) => void;
}

class SocketManager {
  private socket: WebSocket | null = null;
  private subscribedDocuments: Set<string> = new Set();
  private statusHandlers: DocumentStatusHandler = {};
  private reconnectAttempts: number = 0;
  private maxReconnectAttempts: number = 5;
  private reconnectTimer: NodeJS.Timeout | null = null;
  private isConnecting: boolean = false;
  private pingInterval: NodeJS.Timeout | null = null;
  private pendingSubscriptions: Array<{ documentIds: string[]; handler: (data: any) => void }> = [];

  private getWsUrl(): string {
    const wsUrl = API_URL.replace('http://', 'ws://').replace('https://', 'wss://');
    return `${wsUrl}/api/v1/data-feeder/ws/status`;
  }

  private connect(): void {
    // Prevent multiple connection attempts
    if (this.socket) {
      const state = this.socket.readyState;
      if (state === WebSocket.OPEN || state === WebSocket.CONNECTING) {
        return;
      }
      // Clean up closed/closing socket
      if (state === WebSocket.CLOSED || state === WebSocket.CLOSING) {
        this.socket = null;
      }
    }

    if (this.isConnecting) {
      return;
    }

    this.isConnecting = true;
    console.log('Creating single WebSocket connection...');

    try {
      const wsPath = this.getWsUrl();
      this.socket = new WebSocket(wsPath);

      this.socket.onopen = () => {
        console.log('WebSocket connected (single connection for all documents)');
        this.isConnecting = false;
        this.reconnectAttempts = 0;

        // Resubscribe to all previously subscribed documents
        if (this.subscribedDocuments.size > 0) {
          const allSubscribed = Array.from(this.subscribedDocuments);
          this.sendMessage({
            action: 'subscribe',
            document_ids: allSubscribed
          });
          console.log(`Resubscribed to ${allSubscribed.length} document(s) after reconnection`);
        }
        
        // Process pending subscriptions (new ones that came while connecting)
        const pending = [...this.pendingSubscriptions];
        this.pendingSubscriptions = [];
        
        // Collect all new document IDs to subscribe
        const allNewDocs = new Set<string>();
        pending.forEach(({ documentIds, handler }) => {
          // Update handlers for all documents
          documentIds.forEach(id => {
            this.statusHandlers[id] = handler;
            // Track new documents that need subscription
            if (!this.subscribedDocuments.has(id)) {
              allNewDocs.add(id);
              this.subscribedDocuments.add(id);
            }
          });
        });
        
        // Subscribe to all new documents in one message
        if (allNewDocs.size > 0) {
          this.sendMessage({
            action: 'subscribe',
            document_ids: Array.from(allNewDocs)
          });
          console.log(`Processed pending subscription for ${allNewDocs.size} document(s)`);
        }

        // Start ping interval to keep connection alive
        this.startPingInterval();
      };

      this.socket.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data);
          
          // Handle status updates
          if (data.document_id && this.statusHandlers[data.document_id]) {
            this.statusHandlers[data.document_id](data);
            
            // If document is completed or failed, unsubscribe
            if (data.status === 'completed' || data.status === 'failed') {
              setTimeout(() => {
                this.unsubscribe([data.document_id]);
              }, 2000);
            }
          }
        } catch (e) {
          console.error('Failed to parse WebSocket message:', e);
        }
      };

      this.socket.onerror = (error) => {
        console.error('WebSocket error:', error);
        this.isConnecting = false;
      };

      this.socket.onclose = (event) => {
        console.log('WebSocket disconnected:', event.code, event.reason);
        this.isConnecting = false;
        this.stopPingInterval();
        this.socket = null;

        // Attempt to reconnect if we have subscribed documents
        if (this.subscribedDocuments.size > 0 && this.reconnectAttempts < this.maxReconnectAttempts) {
          this.reconnectAttempts++;
          const delay = Math.min(1000 * this.reconnectAttempts, 10000);
          this.reconnectTimer = setTimeout(() => {
            this.connect();
          }, delay);
        }
      };
    } catch (error) {
      console.error('Failed to create WebSocket connection:', error);
      this.isConnecting = false;
    }
  }

  private startPingInterval(): void {
    this.stopPingInterval();
    this.pingInterval = setInterval(() => {
      if (this.socket && this.socket.readyState === WebSocket.OPEN) {
        this.socket.send('ping');
      }
    }, 30000); // Ping every 30 seconds
  }

  private stopPingInterval(): void {
    if (this.pingInterval) {
      clearInterval(this.pingInterval);
      this.pingInterval = null;
    }
  }

  private sendMessage(message: WebSocketMessage): void {
    if (this.socket && this.socket.readyState === WebSocket.OPEN) {
      this.socket.send(JSON.stringify(message));
    } else {
      console.warn('WebSocket not connected, cannot send message');
    }
  }

  subscribe(documentIds: string[], onStatusUpdate: (data: any) => void): void {
    if (!documentIds || documentIds.length === 0) {
      return;
    }

    // Update handlers for all requested documents (even if already subscribed)
    documentIds.forEach(id => {
      this.statusHandlers[id] = onStatusUpdate;
    });

    // Ensure connection is established
    if (!this.socket || this.socket.readyState !== WebSocket.OPEN) {
      // If connecting, queue this subscription (avoid duplicates)
      if (this.isConnecting || (this.socket && this.socket.readyState === WebSocket.CONNECTING)) {
        // Check if already in pending to avoid duplicates
        const alreadyPending = this.pendingSubscriptions.some(
          p => p.documentIds.length === documentIds.length && 
               p.documentIds.every((id, idx) => id === documentIds[idx])
        );
        if (!alreadyPending) {
          this.pendingSubscriptions.push({ documentIds, handler: onStatusUpdate });
        }
        return;
      }
      
      // Start connection
      this.connect();
      this.pendingSubscriptions.push({ documentIds, handler: onStatusUpdate });
      return;
    }

    // Connection is open, subscribe to new documents only
    const newDocuments = documentIds.filter(id => !this.subscribedDocuments.has(id));
    
    if (newDocuments.length === 0) {
      // Already subscribed to all, just handlers updated above
      return;
    }

    // Register new subscriptions
    newDocuments.forEach(id => {
      this.subscribedDocuments.add(id);
    });

    // Send subscribe message
    this.sendMessage({
      action: 'subscribe',
      document_ids: newDocuments
    });

    console.log(`Subscribed to ${newDocuments.length} document(s) via WebSocket`);
  }

  unsubscribe(documentIds: string[]): void {
    if (!this.socket || this.socket.readyState !== WebSocket.OPEN) {
      // Remove from local tracking even if not connected
      documentIds.forEach(id => {
        this.subscribedDocuments.delete(id);
        delete this.statusHandlers[id];
      });
      return;
    }

    const toUnsubscribe = documentIds.filter(id => this.subscribedDocuments.has(id));
    
    if (toUnsubscribe.length === 0) {
      return;
    }

    // Remove from local tracking
    toUnsubscribe.forEach(id => {
      this.subscribedDocuments.delete(id);
      delete this.statusHandlers[id];
    });

    // Send unsubscribe message
    this.sendMessage({
      action: 'unsubscribe',
      document_ids: toUnsubscribe
    });

    console.log(`Unsubscribed from ${toUnsubscribe.length} document(s) via WebSocket`);

    // If no more subscriptions, close connection
    if (this.subscribedDocuments.size === 0) {
      this.disconnect();
    }
  }

  disconnect(): void {
    if (this.reconnectTimer) {
      clearTimeout(this.reconnectTimer);
      this.reconnectTimer = null;
    }

    this.stopPingInterval();

    if (this.socket) {
      this.socket.close(1000, 'Client disconnect');
      this.socket = null;
    }

    this.subscribedDocuments.clear();
    this.statusHandlers = {};
    this.isConnecting = false;
    this.reconnectAttempts = 0;
  }

  isConnected(): boolean {
    return this.socket !== null && this.socket.readyState === WebSocket.OPEN;
  }

  getSubscribedDocuments(): string[] {
    return Array.from(this.subscribedDocuments);
  }
}

export const socketManager = new SocketManager();

