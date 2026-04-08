<template>
  <div class="create-game-page">
    <el-card class="create-game-card">
      <template #header>
        <div class="card-header">
          <h2>创建新游戏</h2>
          <el-button
            :icon="ArrowLeft"
            @click="handleBack"
          >
            返回大厅
          </el-button>
        </div>
      </template>

      <el-form
        ref="formRef"
        :model="form"
        :rules="rules"
        label-position="top"
        class="create-game-form"
      >
        <!-- 房间名称 -->
        <el-form-item label="房间名称" prop="session_name">
          <el-input
            v-model="form.session_name"
            placeholder="请输入房间名称（可选，默认为'房主名's 游戏类型'）"
            clearable
            style="width: 100%"
          />
        </el-form-item>

        <!-- 游戏类型选择 -->
        <el-form-item label="游戏类型" prop="game_type">
          <el-select
            v-model="form.game_type"
            placeholder="请选择游戏类型"
            style="width: 100%"
            @change="handleGameTypeChange"
          >
            <el-option
              v-for="type in gameTypes"
              :key="type.value"
              :label="type.label"
              :value="type.value"
            />
          </el-select>
        </el-form-item>

        <!-- 游戏信息展示（选中游戏类型后显示） -->
        <el-form-item v-if="selectedGameInfo" label="游戏信息">
          <el-card shadow="never" class="game-info-card">
            <div class="game-info-content">
              <div class="info-row">
                <span class="info-label">名称:</span>
                <span class="info-value">{{ selectedGameInfo.name }}</span>
              </div>
              <div class="info-row">
                <span class="info-label">版本:</span>
                <el-tag size="small" type="info">{{ selectedGameInfo.version }}</el-tag>
              </div>
              <div v-if="selectedGameInfo.description" class="info-row description-row">
                <span class="info-label">描述:</span>
                <span class="info-value description">{{ selectedGameInfo.description }}</span>
              </div>
            </div>
          </el-card>
        </el-form-item>

        <!-- 游戏配置 -->
        <el-form-item label="游戏配置">
          <el-card shadow="never" class="config-card">
            <div v-if="!form.game_type" class="config-placeholder">
              <el-icon :size="48" color="#909399"><Setting /></el-icon>
              <p>请先选择游戏类型</p>
            </div>
            <div v-else class="config-content">
              <GameConfigForm
                v-model="form.config"
                :config-format="selectedGameInfo?.config_format || {}"
              />
            </div>
          </el-card>
        </el-form-item>

        <!-- 操作按钮 -->
        <el-form-item>
          <div class="form-actions">
            <el-button @click="handleReset">重置</el-button>
            <el-button
              type="primary"
              :loading="loading"
              @click="handleSubmit"
            >
              创建游戏
            </el-button>
          </div>
        </el-form-item>
      </el-form>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { ArrowLeft, Setting } from '@element-plus/icons-vue'
import type { FormInstance, FormRules } from 'element-plus'
import { gamesApi, gameTypesApi } from '@/api'
import GameConfigForm from '@/components/GameConfigForm.vue'
import type { CreateGameRequest } from '@/types'

const router = useRouter()
const formRef = ref<FormInstance>()
const loading = ref(false)

// 游戏类型列表（从后端获取）
const gameTypes = ref<Array<{ value: string; label: string }>>([])

// 选中的游戏类型详细信息
const selectedGameInfo = ref<{
  name: string
  description: string
  version: string
  config_format: Record<string, any>
} | null>(null)

// 表单数据
const form = reactive({
  session_name: '',
  game_type: '',
  config: {} as Record<string, any>,
})

// 表单验证规则
const rules: FormRules = {
  game_type: [
    { required: true, message: '请选择游戏类型', trigger: 'change' },
  ],
}

// 加载游戏类型列表
async function loadGameTypes() {
  try {
    const types = (await gameTypesApi.getGameTypes()).data
    if (!Array.isArray(types)) {
      console.error('Unexpected response format:', types)
      throw new Error('返回数据格式错误')
    }
    gameTypes.value = types.map(type => ({
      value: type,
      label: type,
    }))
  } catch (err) {
    console.error('Failed to load game types:', err)
    ElMessage.warning('无法加载游戏类型列表')
    gameTypes.value = []
  }
}

// 处理游戏类型选择变化
async function handleGameTypeChange(gameType: string) {
  // 重置配置
  form.config = {}
  selectedGameInfo.value = null

  if (!gameType) {
    return
  }

  // 获取游戏类型详细信息
  try {
    const detail = (await gameTypesApi.getGameTypeConfig(gameType)).data
    if (!detail || typeof detail !== 'object') {
      console.error('Unexpected response format:', detail)
      throw new Error('返回数据格式错误')
    }
    selectedGameInfo.value = {
      name: detail.name || gameType,
      description: detail.description || '',
      version: detail.version || 'unknown',
      config_format: detail.config_format || {},
    }

    // 根据 config_format 初始化默认配置值
    if (detail.config_format && typeof detail.config_format === 'object') {
      const defaultConfig: Record<string, any> = {}
      for (const [key, value] of Object.entries(detail.config_format)) {
        // 如果配置项有 default 值，使用它
        if (value && typeof value === 'object' && 'default' in value) {
          defaultConfig[key] = value.default
        } else {
          defaultConfig[key] = ''
        }
      }
      form.config = defaultConfig
    }
  } catch (err) {
    console.error(`Failed to load details for ${gameType}:`, err)
    ElMessage.error('无法加载游戏类型详细信息')
  }
}

function handleBack() {
  router.push('/')
}

function handleReset() {
  formRef.value?.resetFields()
  form.session_name = ''
  form.config = {}
  selectedGameInfo.value = null
}

async function handleSubmit() {
  if (!formRef.value) return

  await formRef.value.validate(async (valid) => {
    if (!valid) return

    loading.value = true
    try {
      const requestData: CreateGameRequest = {
        game_type: form.game_type,
        config: form.config,
      }
      // 如果填写了房间名称，添加到请求中
      if (form.session_name.trim()) {
        requestData.session_name = form.session_name.trim()
      }
      const gameData = (await gamesApi.createGame(requestData)).data

      if (gameData) {
        ElMessage.success('游戏创建成功')
        router.push(`/game/${gameData.game_id}`)
      }
    } catch (err: any) {
      ElMessage.error(err.response?.data?.error || '创建游戏失败')
    } finally {
      loading.value = false
    }
  })
}

onMounted(() => {
  loadGameTypes()
})
</script>

<style scoped lang="scss">
.create-game-page {
  padding: 24px;
  max-width: 800px;
  margin: 0 auto;
}

.create-game-card {
  :deep(.el-card__header) {
    padding: 16px 20px;
  }
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;

  h2 {
    margin: 0;
    font-size: 20px;
    color: #303133;
  }
}

.create-game-form {
  padding: 20px 0;

  :deep(.el-form-item__label) {
    font-weight: 500;
  }
}

// 游戏信息卡片样式
.game-info-card {
  background: #f5f7fa;
  border: none;
  width: 100%;

  :deep(.el-card__body) {
    padding: 16px 20px;
  }
}

.game-info-content {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.info-row {
  display: flex;
  align-items: center;
  gap: 12px;

  &.description-row {
    align-items: flex-start;
  }
}

.info-label {
  color: #606266;
  font-weight: 500;
  min-width: 50px;
}

.info-value {
  color: #303133;

  &.description {
    flex: 1;
    line-height: 1.6;
  }
}

// 配置卡片样式
.config-card {
  background: #f5f7fa;
  border: none;
  width: 100%;

  :deep(.el-card__body) {
    padding: 20px;
  }
}

.config-placeholder {
  text-align: center;
  padding: 40px 0;
  color: #909399;

  p {
    margin-top: 16px;
  }
}

.config-content {
  width: 100%;
}

.form-actions {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
  margin-top: 20px;
}
</style>
