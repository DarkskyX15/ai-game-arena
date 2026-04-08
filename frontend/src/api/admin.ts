import apiClient from './client'
import type { User, UserRole, Game, GameStatus, GameCountResponse, UserCountResponse } from '@/types'

/**
 * Admin API 封装
 * 提供管理员专用的用户管理和游戏管理接口
 * 后端直接返回对象，不是 ApiResponse 包装格式
 */

export const adminApi = {
  /**
   * 获取用户数量统计
   * 后端直接返回 UserCountResponse
   */
  getUsersCount: () =>
    apiClient.get<UserCountResponse>('/admin/users/count'),

  /**
   * 获取所有用户列表
   * @param params 分页参数
   * 后端直接返回 User[] 数组
   */
  getUsers: (params?: { skip?: number; limit?: number }) =>
    apiClient.get<User[]>('/admin/users', { params }),

  /**
   * 获取用户详情
   * @param userId 用户ID
   * 后端直接返回 User 对象
   */
  getUser: (userId: string) =>
    apiClient.get<User>(`/admin/users/${userId}`),

  /**
   * 更新用户角色
   * @param userId 用户ID
   * @param role 新角色
   * 后端直接返回 User 对象
   */
  updateUserRole: (userId: string, role: UserRole) =>
    apiClient.put<User>(`/admin/users/${userId}/role`, { role }),

  /**
   * 删除用户
   * @param userId 用户ID
   * 后端返回 204 No Content
   */
  deleteUser: (userId: string) =>
    apiClient.delete<void>(`/admin/users/${userId}`),

  /**
   * 获取游戏数量统计（管理员版本）
   * 后端直接返回 GameCountResponse
   */
  getGamesCount: () =>
    apiClient.get<GameCountResponse>('/admin/games/count'),

  /**
   * 获取所有游戏列表（管理员版本）
   * @param params 过滤和分页参数
   * 后端直接返回 Game[] 数组
   */
  getGames: (params?: {
    status?: GameStatus
    game_type?: string
    skip?: number
    limit?: number
  }) => apiClient.get<Game[]>('/admin/games', { params }),

  /**
   * 强制删除游戏
   * @param gameId 游戏ID
   * 后端返回 204 No Content
   */
  deleteGame: (gameId: string) =>
    apiClient.delete<void>(`/admin/games/${gameId}`),
}
