/**
 * API 配置
 *
 * DevTool 由 DevServer 同源提供服务，仅需配置 API 路由前缀。
 */

// ============================================
// 可修改配置
// ============================================

/** API 路由前缀（默认 /api，为空字符串表示无前缀） */
export const API_PREFIX = '/api';

/** DevTool 前端版本 */
export const DEVTOOL_VERSION = '1.0.1';

// ============================================
// 衍生配置（基于当前 origin 自动推导）
// ============================================

const WS_PROTO = window.location.protocol === 'https:' ? 'wss' : 'ws';

/** WebSocket 完整 URL */
export const WS_URL = `${WS_PROTO}://${window.location.host}${API_PREFIX}/ws`;

/** HTTP API 基础路径 */
export const API_BASE_URL = `${window.location.origin}${API_PREFIX}`;

/** 静态文件服务路径（尾斜杠：FILES_URL+'index'=列表，FILES_URL+path=文件） */
export const FILES_URL = `${API_BASE_URL}/files/`;

// ============================================
// 重连配置
// ============================================

/** 重连间隔（毫秒） */
export const RECONNECT_INTERVAL = 3000;

/** 最大重连次数 */
export const MAX_RECONNECT_ATTEMPTS = 5;

/** 心跳间隔（毫秒） */
export const HEARTBEAT_INTERVAL = 30000;

/** 状态轮询间隔（毫秒） */
export const STATE_POLL_INTERVAL = 10000;
