import apiClient from './client'
import type { User, ApiKey, LoginResponse } from '@/types'

/**
 * 登录请求（适配后端 OAuth2PasswordRequestForm）
 */
export interface LoginRequest {
  username: string // 可以是用户名或邮箱
  password: string
}

/**
 * 注册请求
 * 与后端 UserCreate 保持一致
 */
export interface RegisterRequest {
  username: string
  email: string
  password: string
}

/**
 * 认证相关 API
 */
export const authApi = {
  /**
   * 用户登录
   * 注意：后端使用 OAuth2PasswordRequestForm，需要以 form-urlencoded 格式发送
   * 后端直接返回 TokenResponse，不是 ApiResponse 包装格式
   */
  login: (data: LoginRequest) =>
    apiClient.post<LoginResponse>(
      '/auth/login',
      new URLSearchParams({
        username: data.username,
        password: data.password,
      }),
      {
        headers: {
          'Content-Type': 'application/x-www-form-urlencoded',
        },
      }
    ),

  /**
   * 用户注册
   * 后端直接返回 User 对象
   */
  register: (data: RegisterRequest) =>
    apiClient.post<User>('/auth/register', data),

  /**
   * 获取当前用户信息
   * 后端直接返回 User 对象，不是 ApiResponse 包装格式
   */
  getProfile: () => apiClient.get<User>('/auth/me'),

  /**
   * 更新用户信息
   * 后端直接返回 User 对象
   */
  updateProfile: (data: Partial<User>) =>
    apiClient.put<User>('/auth/me', data),

  /**
   * 修改密码
   * 后端返回 200 成功，无数据
   */
  changePassword: (data: { current_password: string; new_password: string }) =>
    apiClient.post<void>('/auth/change-password', data),
}

/**
 * API Key 管理 API
 * 后端直接返回对象，不是 ApiResponse 包装格式
 */
export const apiKeyApi = {
  /**
   * 获取 API Key 列表
   * 后端直接返回 ApiKey[] 数组
   */
  getApiKeys: () => apiClient.get<ApiKey[]>('/auth/api-keys'),

  /**
   * 创建 API Key
   * 后端直接返回 ApiKey 对象
   */
  createApiKey: (name: string) =>
    apiClient.post<ApiKey>('/auth/api-keys', { name }),

  /**
   * 删除 API Key
   * @param api_key_id API Key ID
   * 后端返回 204 No Content
   */
  deleteApiKey: (api_key_id: string) =>
    apiClient.delete<void>(`/auth/api-keys/${api_key_id}`),
}
