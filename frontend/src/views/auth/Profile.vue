<template>
  <div class="profile-container">
    <el-row :gutter="20">
      <!-- 左侧：用户信息 -->
      <el-col :xs="24" :md="12">
        <el-card class="profile-card" shadow="hover">
          <template #header>
            <div class="card-header">
              <span>个人信息</span>
              <el-tag :type="roleType">{{ roleText }}</el-tag>
            </div>
          </template>

          <el-form
            ref="profileFormRef"
            :model="profileForm"
            :rules="profileRules"
            label-position="top"
          >
            <el-form-item label="用户ID">
              <el-input :model-value="authStore.user?.user_id" disabled />
            </el-form-item>

            <el-form-item label="用户名" prop="username">
              <el-input v-model="profileForm.username" placeholder="请输入用户名" />
            </el-form-item>

            <el-form-item label="邮箱" prop="email">
              <el-input v-model="profileForm.email" placeholder="请输入邮箱" />
            </el-form-item>

            <el-form-item label="注册时间">
              <el-input :model-value="formatDate(authStore.user?.created_at)" disabled />
            </el-form-item>

            <el-form-item>
              <el-button
                type="primary"
                :loading="authStore.loading"
                @click="handleUpdateProfile"
              >
                保存修改
              </el-button>
            </el-form-item>
          </el-form>
        </el-card>

        <!-- 修改密码 -->
        <el-card class="password-card" shadow="hover">
          <template #header>
            <span>修改密码</span>
          </template>

          <el-form
            ref="passwordFormRef"
            :model="passwordForm"
            :rules="passwordRules"
            label-position="top"
          >
            <el-form-item label="当前密码" prop="currentPassword">
              <el-input
                v-model="passwordForm.currentPassword"
                type="password"
                placeholder="请输入当前密码"
                show-password
              />
            </el-form-item>

            <el-form-item label="新密码" prop="newPassword">
              <el-input
                v-model="passwordForm.newPassword"
                type="password"
                placeholder="请输入新密码"
                show-password
              />
            </el-form-item>

            <el-form-item label="确认新密码" prop="confirmPassword">
              <el-input
                v-model="passwordForm.confirmPassword"
                type="password"
                placeholder="请再次输入新密码"
                show-password
              />
            </el-form-item>

            <el-form-item>
              <el-button
                type="primary"
                :loading="authStore.loading"
                @click="handleChangePassword"
              >
                修改密码
              </el-button>
            </el-form-item>
          </el-form>
        </el-card>
      </el-col>

      <!-- 右侧：API Key 管理 -->
      <el-col :xs="24" :md="12">
        <el-card class="apikey-card" shadow="hover">
          <template #header>
            <div class="card-header">
              <span>API Key 管理</span>
              <el-button type="primary" size="small" @click="showCreateDialog = true">
                创建 API Key
              </el-button>
            </div>
          </template>

          <el-table
            v-if="authStore.apiKeys.length > 0"
            :data="authStore.apiKeys"
            style="width: 100%"
            v-loading="loadingKeys"
          >
            <el-table-column prop="name" label="名称" min-width="120" />
            <el-table-column prop="created_at" label="创建时间" min-width="180">
              <template #default="{ row }">
                {{ formatDate(row.created_at) }}
              </template>
            </el-table-column>
            <el-table-column prop="is_active" label="状态" width="80">
              <template #default="{ row }">
                <el-tag :type="row.is_active ? 'success' : 'danger'" size="small">
                  {{ row.is_active ? '有效' : '无效' }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column label="操作" width="80" fixed="right">
              <template #default="{ row }">
                <el-button
                  type="danger"
                  link
                  size="small"
                  @click="handleDeleteApiKey(row.api_key_id)"
                >
                  删除
                </el-button>
              </template>
            </el-table-column>
          </el-table>

          <el-empty v-else description="暂无 API Key" />
        </el-card>

        <!-- 缓存管理 -->
        <el-card class="cache-card" shadow="hover">
          <template #header>
            <div class="card-header">
              <span>视觉渲染器缓存</span>
            </div>
          </template>

          <el-empty v-if="cacheStats.entryCount === 0" description="暂无缓存数据" />

          <template v-else>
            <div class="cache-info">
              <p>已缓存 {{ cacheStats.entryCount }} 个游戏的渲染器</p>
              <div
                v-for="entry in cacheStats.entries"
                :key="entry.gameType"
                class="cache-entry"
              >
                <span class="cache-game-type">{{ entry.gameType }}</span>
                <span class="cache-version">v{{ entry.version }}</span>
                <span class="cache-time">{{ formatDate(entry.cachedAt) }}</span>
              </div>
            </div>

            <el-button
              type="danger"
              :loading="clearingCache"
              style="margin-top: 16px"
              @click="handleClearCache"
            >
              清除所有缓存
            </el-button>
          </template>
        </el-card>
      </el-col>
    </el-row>

    <!-- 创建 API Key 对话框 -->
    <el-dialog v-model="showCreateDialog" title="创建 API Key" width="400px">
      <el-form ref="apiKeyFormRef" :model="apiKeyForm" :rules="apiKeyRules" label-position="top">
        <el-form-item label="名称" prop="name">
          <el-input v-model="apiKeyForm.name" placeholder="请输入 API Key 名称" />
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="showCreateDialog = false">取消</el-button>
        <el-button type="primary" :loading="authStore.loading" @click="handleCreateApiKey">
          创建
        </el-button>
      </template>
    </el-dialog>

    <!-- 显示新创建的 API Key -->
    <el-dialog v-model="showNewKeyDialog" title="API Key 创建成功" width="500px">
      <el-alert
        title="请立即复制并保存您的 API Key"
        description="此 API Key 只会显示一次，关闭后将无法再次查看"
        type="warning"
        :closable="false"
        show-icon
        style="margin-bottom: 16px"
      />

      <div class="api-key-display">
        <el-input v-model="newApiKey" readonly type="textarea" :rows="3" />
        <el-button type="primary" @click="copyApiKey" style="margin-top: 12px">
          复制到剪贴板
        </el-button>
      </div>

      <template #footer>
        <el-button type="primary" @click="showNewKeyDialog = false">我已保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import type { FormInstance, FormRules } from 'element-plus'
import { useAuthStore } from '@/stores/auth'
import { visualizerCache } from '@/utils/visualizerCache'

const authStore = useAuthStore()
const profileFormRef = ref<FormInstance>()
const passwordFormRef = ref<FormInstance>()
const apiKeyFormRef = ref<FormInstance>()
const loadingKeys = ref(false)

// 对话框状态
const showCreateDialog = ref(false)
const showNewKeyDialog = ref(false)
const newApiKey = ref('')

// 缓存统计
const cacheStats = reactive<{
  entryCount: number
  entries: Array<{ gameType: string; version: string; cachedAt: number }>
}>({ entryCount: 0, entries: [] })
const clearingCache = ref(false)

// 角色显示
const roleType = computed(() => {
  switch (authStore.user?.role) {
    case 'admin':
      return 'danger'
    case 'trusted':
      return 'success'
    default:
      return 'info'
  }
})

const roleText = computed(() => {
  switch (authStore.user?.role) {
    case 'admin':
      return '管理员'
    case 'trusted':
      return '信任用户'
    default:
      return '普通用户'
  }
})

// 个人信息表单
const profileForm = reactive({
  username: '',
  email: '',
})

const profileRules: FormRules = {
  username: [
    { required: true, message: '请输入用户名', trigger: 'blur' },
    { min: 3, max: 30, message: '长度在 3 到 30 个字符', trigger: 'blur' },
  ],
  email: [
    { required: true, message: '请输入邮箱', trigger: 'blur' },
    { type: 'email', message: '请输入正确的邮箱格式', trigger: 'blur' },
  ],
}

// 密码表单
const passwordForm = reactive({
  currentPassword: '',
  newPassword: '',
  confirmPassword: '',
})

const validateConfirmPassword = (_rule: any, value: string, callback: any) => {
  if (value === '') {
    callback(new Error('请再次输入新密码'))
  } else if (value !== passwordForm.newPassword) {
    callback(new Error('两次输入密码不一致'))
  } else {
    callback()
  }
}

const passwordRules: FormRules = {
  currentPassword: [{ required: true, message: '请输入当前密码', trigger: 'blur' }],
  newPassword: [
    { required: true, message: '请输入新密码', trigger: 'blur' },
    { min: 6, max: 50, message: '长度在 6 到 50 个字符', trigger: 'blur' },
  ],
  confirmPassword: [
    { required: true, validator: validateConfirmPassword, trigger: 'blur' },
  ],
}

// API Key 表单
const apiKeyForm = reactive({
  name: '',
})

const apiKeyRules: FormRules = {
  name: [
    { required: true, message: '请输入 API Key 名称', trigger: 'blur' },
    { min: 1, max: 50, message: '长度在 1 到 50 个字符', trigger: 'blur' },
  ],
}

// 更新个人信息
const handleUpdateProfile = async () => {
  if (!profileFormRef.value) return

  await profileFormRef.value.validate(async (valid) => {
    if (valid) {
      const success = await authStore.updateProfile({
        username: profileForm.username,
        email: profileForm.email,
      })

      if (success) {
        ElMessage.success('个人信息更新成功')
      } else {
        ElMessage.error(authStore.error || '更新失败')
      }
    }
  })
}

// 修改密码
const handleChangePassword = async () => {
  if (!passwordFormRef.value) return

  await passwordFormRef.value.validate(async (valid) => {
    if (valid) {
      const success = await authStore.changePassword(
        passwordForm.currentPassword,
        passwordForm.newPassword
      )

      if (success) {
        ElMessage.success('密码修改成功')
        // 清空表单
        passwordForm.currentPassword = ''
        passwordForm.newPassword = ''
        passwordForm.confirmPassword = ''
        passwordFormRef.value?.resetFields()
      } else {
        ElMessage.error(authStore.error || '修改密码失败')
      }
    }
  })
}

// 创建 API Key
const handleCreateApiKey = async () => {
  if (!apiKeyFormRef.value) return

  await apiKeyFormRef.value.validate(async (valid) => {
    if (valid) {
      const key = await authStore.createApiKey(apiKeyForm.name)

      if (key) {
        showCreateDialog.value = false
        newApiKey.value = key
        showNewKeyDialog.value = true
        apiKeyForm.name = ''
        apiKeyFormRef.value?.resetFields()
      } else {
        ElMessage.error(authStore.error || '创建 API Key 失败')
      }
    }
  })
}

// 删除 API Key
const handleDeleteApiKey = async (apiKeyId: string) => {
  try {
    await ElMessageBox.confirm('确定要删除这个 API Key 吗？', '提示', {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning',
    })

    const success = await authStore.deleteApiKey(apiKeyId)

    if (success) {
      ElMessage.success('API Key 删除成功')
    } else {
      ElMessage.error(authStore.error || '删除失败')
    }
  } catch {
    // 用户取消
  }
}

// 复制 API Key
const copyApiKey = async () => {
  try {
    await navigator.clipboard.writeText(newApiKey.value)
    ElMessage.success('已复制到剪贴板')
  } catch {
    ElMessage.warning('自动复制失败，请手动复制')
  }
}

// 格式化日期
const formatDate = (dateStr?: string | number) => {
  if (!dateStr) return '-'
  const date = new Date(dateStr)
  return date.toLocaleString('zh-CN')
}

// 获取缓存统计
async function fetchCacheStats() {
  const stats = await visualizerCache.getStats()
  cacheStats.entryCount = stats.entryCount
  cacheStats.entries = stats.entries
}

// 清除所有缓存
async function handleClearCache() {
  try {
    await ElMessageBox.confirm(
      '确定要清除所有游戏渲染器的本地缓存吗？清除后再次进入游戏房间时需要重新下载，但不会影响游戏数据。',
      '确认清除缓存',
      {
        confirmButtonText: '确定清除',
        cancelButtonText: '取消',
        type: 'warning',
      }
    )
  } catch {
    return
  }

  clearingCache.value = true
  await visualizerCache.clearAll()
  clearingCache.value = false
  cacheStats.entryCount = 0
  cacheStats.entries = []
  ElMessage.success('缓存已清除')
}

// 页面加载时获取数据
onMounted(async () => {
  // 初始化表单数据
  if (authStore.user) {
    profileForm.username = authStore.user.username
    profileForm.email = authStore.user.email
  }

  // 获取 API Key 列表
  loadingKeys.value = true
  await authStore.fetchApiKeys()
  loadingKeys.value = false

  // 获取缓存统计
  fetchCacheStats()
})
</script>

<style scoped lang="scss">
.profile-container {
  padding: 20px;
  max-width: 1200px;
  margin: 0 auto;
}

.profile-card,
.password-card,
.apikey-card,
.cache-card {
  margin-bottom: 20px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.api-key-display {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

:deep(.el-card__header) {
  font-weight: 600;
}

.cache-info {
  margin-bottom: 8px;

  p {
    margin: 0 0 8px;
    color: #606266;
  }
}

.cache-entry {
  display: flex;
  gap: 12px;
  padding: 4px 0;
  font-size: 0.85em;
  color: #909399;

  .cache-game-type {
    font-weight: 500;
    color: #303133;
  }
}
</style>
