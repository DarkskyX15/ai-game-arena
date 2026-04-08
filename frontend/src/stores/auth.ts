import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import type { User, ApiKey } from '@/types'
import { authApi, apiKeyApi } from '@/api'

export const useAuthStore = defineStore('auth', () => {
  // State
  const token = ref<string | null>(localStorage.getItem('token'))
  const user = ref<User | null>(null)
  const apiKeys = ref<ApiKey[]>([])
  const loading = ref(false)
  const error = ref<string | null>(null)

  // Getters
  const isLoggedIn = computed(() => !!token.value)
  const isAdmin = computed(() => user.value?.role === 'admin')
  const isTrusted = computed(() => user.value?.role === 'trusted' || user.value?.role === 'admin')

  // Actions

  /**
   * 用户登录
   * @param username 用户名或邮箱
   * @param password 密码
   */
  async function login(username: string, password: string): Promise<boolean> {
    loading.value = true
    error.value = null

    try {
      // 后端直接返回 LoginResponse，不是 ApiResponse 包装格式
      const loginData = (await authApi.login({ username, password })).data

      if (loginData.access_token) {
        token.value = loginData.access_token
        localStorage.setItem('token', loginData.access_token)

        // 登录成功后获取用户信息
        await fetchProfile()
        return true
      }

      error.value = '登录失败'
      return false
    } catch (err: any) {
      error.value = err.response?.data?.detail || err.message || '登录失败'
      return false
    } finally {
      loading.value = false
    }
  }

  /**
   * 用户注册
   * @param username 用户名
   * @param email 邮箱
   * @param password 密码
   */
  async function register(username: string, email: string, password: string): Promise<boolean> {
    loading.value = true
    error.value = null

    try {
      // 后端直接返回 User 对象
      const userData = (await authApi.register({ username, email, password })).data

      if (userData && userData.user_id) {
        return true
      }

      error.value = '注册失败'
      return false
    } catch (err: any) {
      error.value = err.response?.data?.detail || err.message || '注册失败'
      return false
    } finally {
      loading.value = false
    }
  }

  /**
   * 获取用户信息
   */
  async function fetchProfile(): Promise<boolean> {
    if (!token.value) return false

    try {
      // 后端直接返回 User 对象，不是 ApiResponse 包装格式
      const userData = (await authApi.getProfile()).data

      if (userData && userData.user_id) {
        user.value = userData
        return true
      }

      return false
    } catch (err: any) {
      if (err.response?.status === 401) {
        // Token 无效，清除登录状态
        logout()
      }
      return false
    }
  }

  /**
   * 更新用户信息
   * @param data 更新的数据
   * 后端直接返回 User 对象
   */
  async function updateProfile(data: { username?: string; email?: string }): Promise<boolean> {
    loading.value = true
    error.value = null

    try {
      const userData = (await authApi.updateProfile(data)).data

      if (userData && userData.user_id) {
        user.value = userData
        return true
      }

      error.value = '更新失败'
      return false
    } catch (err: any) {
      error.value = err.response?.data?.detail || err.message || '更新失败'
      return false
    } finally {
      loading.value = false
    }
  }

  /**
   * 修改密码
   * @param currentPassword 当前密码
   * @param newPassword 新密码
   * 后端返回 200 成功，无数据
   */
  async function changePassword(currentPassword: string, newPassword: string): Promise<boolean> {
    loading.value = true
    error.value = null

    try {
      await authApi.changePassword({
        current_password: currentPassword,
        new_password: newPassword,
      })

      // 修改成功
      return true
    } catch (err: any) {
      error.value = err.response?.data?.detail || err.message || '修改密码失败'
      return false
    } finally {
      loading.value = false
    }
  }

  /**
   * 获取 API Key 列表
   * 后端直接返回 ApiKey[] 数组
   */
  async function fetchApiKeys(): Promise<boolean> {
    try {
      const apiKeysData = (await apiKeyApi.getApiKeys()).data

      if (Array.isArray(apiKeysData)) {
        apiKeys.value = apiKeysData
        return true
      }

      return false
    } catch (err: any) {
      error.value = err.response?.data?.detail || err.message || '获取 API Key 失败'
      return false
    }
  }

  /**
   * 创建 API Key
   * @param name API Key 名称
   * 后端直接返回 ApiKey 对象
   */
  async function createApiKey(name: string): Promise<string | null> {
    loading.value = true
    error.value = null

    try {
      const apiKeyData = (await apiKeyApi.createApiKey(name)).data

      if (apiKeyData && apiKeyData.api_key_id) {
        // 重新获取列表
        await fetchApiKeys()
        return apiKeyData.key || null
      }

      error.value = '创建 API Key 失败'
      return null
    } catch (err: any) {
      error.value = err.response?.data?.detail || err.message || '创建 API Key 失败'
      return null
    } finally {
      loading.value = false
    }
  }

  /**
   * 删除 API Key
   * @param apiKeyId API Key ID
   * 后端返回 204 No Content，成功则无异常抛出
   */
  async function deleteApiKey(apiKeyId: string): Promise<boolean> {
    loading.value = true
    error.value = null

    try {
      await apiKeyApi.deleteApiKey(apiKeyId)

      // 删除成功，重新获取列表
      await fetchApiKeys()
      return true
    } catch (err: any) {
      error.value = err.response?.data?.detail || err.message || '删除 API Key 失败'
      return false
    } finally {
      loading.value = false
    }
  }

  /**
   * 用户登出
   */
  function logout(): void {
    token.value = null
    user.value = null
    apiKeys.value = []
    error.value = null
    localStorage.removeItem('token')
  }

  /**
   * 清除错误信息
   */
  function clearError(): void {
    error.value = null
  }

  return {
    // State
    token,
    user,
    apiKeys,
    loading,
    error,
    // Getters
    isLoggedIn,
    isAdmin,
    isTrusted,
    // Actions
    login,
    register,
    fetchProfile,
    updateProfile,
    changePassword,
    fetchApiKeys,
    createApiKey,
    deleteApiKey,
    logout,
    clearError,
  }
})
