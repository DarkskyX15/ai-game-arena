/**
 * API 配置
 * 
 * 修改以下配置以适配你的后端服务
 */

// ============================================
// 后端连接配置 - 修改这里即可
// ============================================

/** WebSocket 服务器地址 */
export const WS_HOST = 'localhost';

/** WebSocket 服务器端口 */
export const WS_PORT = 8001;

/** API 路由前缀（默认 /api，为空字符串表示无前缀） */
export const API_PREFIX = '/api';

// ============================================
// 衍生配置（通常不需要修改）
// ============================================

/** WebSocket 完整 URL */
export const WS_URL = `ws://${WS_HOST}:${WS_PORT}${API_PREFIX}/ws`;

/** HTTP API 基础路径 */
export const API_BASE_URL = `http://${WS_HOST}:${WS_PORT}${API_PREFIX}`;

/** 静态文件服务路径 */
export const FILES_URL = `${API_BASE_URL}/files`;

// ============================================
// 重连配置
// ============================================

/** 重连间隔（毫秒） */
export const RECONNECT_INTERVAL = 3000;

/** 最大重连次数 */
export const MAX_RECONNECT_ATTEMPTS = 5;

/** 心跳间隔（毫秒） */
export const HEARTBEAT_INTERVAL = 30000;
