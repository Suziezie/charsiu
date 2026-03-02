import { CONFIG } from '../constants/config';
import type { ClientMessage, ServerMessage } from '../types/messages';

type MessageHandler = (message: ServerMessage) => void;
type ConnectHandler = () => void;

class WebSocketService {
  private ws: WebSocket | null = null;
  private messageHandlers: Set<MessageHandler> = new Set();
  private connectHandlers: Set<ConnectHandler> = new Set();
  private reconnectAttempts = 0;
  private reconnectTimer: number | null = null;
  private _isConnected = false;

  get isConnected(): boolean {
    return this._isConnected;
  }

  connect(): void {
    if (this.ws?.readyState === WebSocket.OPEN) {
      return;
    }

    try {
      this.ws = new WebSocket(CONFIG.WS_URL);

      this.ws.onopen = () => {
        console.log('[WS] Connected');
        this._isConnected = true;
        this.reconnectAttempts = 0;
        // 触发连接回调
        this.connectHandlers.forEach((handler) => handler());
      };

      this.ws.onmessage = (event: MessageEvent) => {
        try {
          const message: ServerMessage = JSON.parse(event.data);
          console.log('[WS] Received:', message.type, message);
          this.messageHandlers.forEach((handler) => handler(message));
        } catch (e) {
          console.error('[WS] Parse error:', e);
        }
      };

      this.ws.onerror = (event) => {
        console.error('[WS] Error:', event);
      };

      this.ws.onclose = () => {
        console.log('[WS] Disconnected');
        this._isConnected = false;
        this.scheduleReconnect();
      };
    } catch (e) {
      console.error('[WS] Connection failed:', e);
      this.scheduleReconnect();
    }
  }

  disconnect(): void {
    if (this.reconnectTimer) {
      clearTimeout(this.reconnectTimer);
      this.reconnectTimer = null;
    }
    this.reconnectAttempts = CONFIG.WS_RECONNECT.MAX_RETRIES; // prevent reconnect
    if (this.ws) {
      this.ws.close();
      this.ws = null;
    }
    this._isConnected = false;
  }

  send(message: ClientMessage): void {
    if (this.ws?.readyState === WebSocket.OPEN) {
      console.log('[WS] Sending:', message.type, message);
      this.ws.send(JSON.stringify(message));
    } else {
      console.warn('[WS] Not connected, message dropped', message.type);
    }
  }

  onMessage(handler: MessageHandler): () => void {
    this.messageHandlers.add(handler);
    return () => {
      this.messageHandlers.delete(handler);
    };
  }

  onConnect(handler: ConnectHandler): () => void {
    this.connectHandlers.add(handler);
    // 如果已经连接，立即触发
    if (this._isConnected) {
      handler();
    }
    return () => {
      this.connectHandlers.delete(handler);
    };
  }

  private scheduleReconnect(): void {
    if (this.reconnectAttempts >= CONFIG.WS_RECONNECT.MAX_RETRIES) {
      console.log('[WS] Max reconnect attempts reached');
      return;
    }

    const delay = Math.min(
      CONFIG.WS_RECONNECT.INITIAL_DELAY_MS * Math.pow(2, this.reconnectAttempts),
      CONFIG.WS_RECONNECT.MAX_DELAY_MS,
    );

    console.log(`[WS] Reconnecting in ${delay}ms (attempt ${this.reconnectAttempts + 1})`);

    this.reconnectTimer = window.setTimeout(() => {
      this.reconnectAttempts++;
      this.connect();
    }, delay);
  }
}

export const wsService = new WebSocketService();
