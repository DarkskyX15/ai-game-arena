import apiClient from './client'
import type {
  Game,
  CreateGameRequest,
  VisualizerManifest,
  SystemEventRequest,
} from '@/types'

/**
 * 游戏相关 API
 * 注意：join/leave/ready 功能通过 WebSocket 实现
 * 后端直接返回对象，不是 ApiResponse 包装格式
 */
export const gamesApi = {
  /**
   * 获取游戏列表
   * 后端直接返回 Game[] 数组
   * 使用 skip/limit 分页
   */
  getGames: (params?: {
    skip?: number
    limit?: number
    status?: string
    gameType?: string
  }) => apiClient.get<Game[]>('/games', { params }),

  /**
   * 获取游戏详情
   * 后端直接返回 Game 对象
   */
  getGame: (game_id: string) =>
    apiClient.get<Game>(`/games/${game_id}`),

  /**
   * 创建游戏
   * 后端直接返回 Game 对象
   */
  createGame: (data: CreateGameRequest) =>
    apiClient.post<Game>('/games', data),

  /**
   * 启动游戏（房主）
   * 后端直接返回 Game 对象
   */
  startGame: (game_id: string) =>
    apiClient.post<Game>(`/games/${game_id}/start`),

  /**
   * 销毁游戏（房主）
   * 后端返回 204 No Content
   */
  destroyGame: (game_id: string) =>
    apiClient.delete<void>(`/games/${game_id}`),

  /**
   * 发送系统事件
   * 可用于：踢出玩家、强制结束等
   * 后端返回 SystemEventResponse
   */
  sendSystemEvent: (game_id: string, data: SystemEventRequest) =>
    apiClient.post<any>(`/games/${game_id}/system-event`, data),

  // ===== 以下功能通过 WebSocket 实现，非 HTTP API =====

  /**
   * 加入游戏 - 通过 WebSocket 实现
   * WebSocket 连接建立时自动加入
   */
  // joinGame: (game_id: string) => ...

  /**
   * 离开游戏 - 通过 WebSocket 实现
   * WebSocket 断开连接时自动离开
   */
  // leaveGame: (game_id: string) => ...

  /**
   * 准备/取消准备 - 通过 WebSocket 实现
   */
  // setReady: (game_id: string, ready: boolean) => ...

  /**
   * 暂停游戏
   * 注意：需要管理员权限（trusted）
   * 后端返回 SystemEventResponse
   */
  pauseGame: (game_id: string, reason?: string) =>
    apiClient.post<any>(`/games/${game_id}/pause`, {
      reason: reason || 'admin',
    }),

  /**
   * 恢复游戏
   * 注意：需要管理员权限（trusted）
   * 后端返回 SystemEventResponse
   */
  resumeGame: (game_id: string) =>
    apiClient.post<any>(`/games/${game_id}/resume`),
}

/**
 * Visualizer 相关 API
 * 后端直接返回对象
 */
export const visualizerApi = {
  /**
   * 获取 Visualizer 版本
   * 后端直接返回 { version: string }
   */
  getVersion: (game_type: string) =>
    apiClient.get<{ version: string }>(
      `/imports/${game_type}/version`
    ),

  /**
   * 获取 Visualizer 清单
   * 后端直接返回 VisualizerManifest
   */
  getManifest: (game_type: string) =>
    apiClient.get<VisualizerManifest>(`/imports/${game_type}`),

  /**
   * 下载 Visualizer 文件
   * 后端返回原始文件内容，使用 responseType: 'text' 获取文本
   */
  getFile: (hash: string) =>
    apiClient.get<string>(`/files/${hash}`, { responseType: 'text' }),
}

/**
 * 游戏类型相关 API
 * 后端直接返回对象
 */
export const gameTypesApi = {
  /**
   * 获取支持的游戏类型列表
   * 后端直接返回字符串数组
   */
  getGameTypes: () => apiClient.get<string[]>('/types'),

  /**
   * 获取指定游戏类型的详细信息
   * 后端返回 GameTypeInfo（包含名称、描述、版本、配置格式）
   */
  getGameTypeConfig: (gameType: string) =>
    apiClient.get<{
      game_type: string
      name: string
      description: string
      version: string
      config_format: Record<string, any>
    }>(`/types/${gameType}/config`),
}
