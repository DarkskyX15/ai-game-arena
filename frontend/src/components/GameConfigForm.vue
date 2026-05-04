<template>
  <div class="game-config-form">
    <div v-if="hasConfig" class="config-container">
      <el-form label-position="top">
        <!-- 遍历顶层配置项 -->
        <ConfigItem
          v-for="(config, key) in configFormat"
          :key="key"
          :config="config"
          :path="key"
          v-model="formData[key]"
        />
      </el-form>
    </div>
    <el-empty v-else description="该游戏类型暂无配置项" />
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, onMounted } from 'vue'
import ConfigItem from './config-form/ConfigItem.vue'

// 配置项定义接口
interface ConfigItemDef {
  type: 'int' | 'float' | 'str' | 'bool' | 'group' | 'json'
  name: string
  description?: string
  default?: any
  required?: boolean
  extras?: {
    type?: 'enum' | 'slider'
    options?: any[]
    min?: number
    max?: number
    step?: number
  }
  values?: Record<string, ConfigItemDef>
}

// 组件属性
interface Props {
  configFormat: Record<string, ConfigItemDef>
  modelValue: Record<string, any>
}

const props = defineProps<Props>()
const emit = defineEmits<{
  'update:modelValue': [value: Record<string, any>]
}>()

// 表单数据
const formData = ref<Record<string, any>>({})

// 是否有配置项
const hasConfig = computed(() => {
  return props.configFormat && Object.keys(props.configFormat).length > 0
})

/**
 * 递归构建默认值对象
 * @param configFormat 配置格式定义
 * @returns 默认值对象
 */
function buildDefaultValues(configFormat: Record<string, ConfigItemDef>): Record<string, any> {
  const result: Record<string, any> = {}

  for (const [key, config] of Object.entries(configFormat)) {
    if (config.type === 'group') {
      // group 类型递归处理子项
      result[key] = buildDefaultValues(config.values || {})
    } else {
      // 使用 default 值
      result[key] = config.default
    }
  }

  return result
}

/**
 * 深度合并对象（简化版）
 * 用 source 的值覆盖 target 的值
 */
function deepMerge(target: Record<string, any>, source: Record<string, any>): Record<string, any> {
  const result: Record<string, any> = { ...target }

  for (const key of Object.keys(source)) {
    if (source[key] !== undefined) {
      if (
        typeof source[key] === 'object' &&
        source[key] !== null &&
        !Array.isArray(source[key])
      ) {
        // 如果 result[key] 不是对象，先初始化为空对象
        if (typeof result[key] !== 'object' || result[key] === null || Array.isArray(result[key])) {
          result[key] = {}
        }
        // 递归合并对象
        result[key] = deepMerge(result[key], source[key])
      } else {
        // 直接覆盖，但跳过空字符串（保留 target 的默认值）
        // 空字符串通常表示 group 类型被错误地初始化了
        if (source[key] !== '') {
          result[key] = source[key]
        }
      }
    }
  }

  return result
}

/**
 * 初始化表单数据
 */
function initFormData() {
  // 1. 从 configFormat 提取默认值
  const defaults = buildDefaultValues(props.configFormat)

  // 2. 用外部 modelValue 覆盖默认值（deepMerge 会跳过空字符串）
  formData.value = deepMerge(defaults, props.modelValue || {})
}

// 组件挂载时初始化
onMounted(() => {
  initFormData()
})

// 监听 configFormat 变化，重新初始化
watch(() => props.configFormat, () => {
  initFormData()
}, { deep: true })

// 监听 formData 变化，同步到父组件
// 使用 flush: 'post' 避免在父组件更新期间触发
let isUpdating = false
watch(formData, (newValue) => {
  // 防止递归：如果正在更新中，跳过
  if (isUpdating) return
  
  isUpdating = true
  emit('update:modelValue', newValue)
  // 使用 nextTick 确保在下一个 tick 重置标志
  setTimeout(() => {
    isUpdating = false
  }, 0)
}, { deep: true, flush: 'post' })

// 监听外部 modelValue 变化，同步到表单
// 只在初始化或 configFormat 变化后首次同步，避免与 formData watch 形成循环
let isInitialized = false
watch(() => props.modelValue, (newValue) => {
  // 只在未初始化时同步，或者当 configFormat 变化导致重新初始化时
  if (!isInitialized && newValue && Object.keys(newValue).length > 0) {
    formData.value = deepMerge(formData.value, newValue)
    isInitialized = true
  }
}, { deep: true, once: true }) // 使用 once: true 只执行一次
</script>

<style scoped lang="scss">
.game-config-form {
  width: 100%;
}

.config-container {
  width: 100%;
  padding: 16px 0;
}

:deep(.el-form-item) {
  margin-bottom: 20px;

  &:last-child {
    margin-bottom: 0;
  }
}

:deep(.el-form-item__label) {
  font-weight: 500;
  color: #303133;
  padding-bottom: 4px;
}
</style>
