/**
 * Application configuration
 *
 * Uses Vite environment variables (prefixed with VITE_)
 * Falls back to sensible defaults for development and production
 */

/**
 * Get the API base URL for WebSocket connections
 *
 * The dev server doesn't proxy WebSockets, so in development they go straight to the
 * backend. Otherwise they use the same address and /api path as every other request.
 */
export function getWebSocketBaseUrl(): string {
  const envUrl = import.meta.env.VITE_WEBSOCKET_BASE_URL;
  if (envUrl) return envUrl;
  return import.meta.env.DEV
    ? "localhost:8080"
    : `${window.location.host}/api`;
}

/**
 * Get the protocol for WebSocket connections (ws or wss)
 */
export function getWebSocketProtocol(): string {
  return window.location.protocol === "https:" ? "wss:" : "ws:";
}
