<template>
  <!-- group 类型：可折叠面板 -->
  <div v-if="config.type === 'group'" class="config-group">
    <el-collapse v-model="activeNames">
      <el-collapse-item :title="config.name" :name="path">
        <p v-if="config.description" class="group-description">{{ config.description }}</p>
        <!-- 递归渲染子项 -->
        <div class="group-content">
          <div v-for="(subItem, key) in config.values" :key="key" class="sub-item">
            <ConfigItem
              :config="subItem"
              :path="`${path}.${key}`"
              :modelValue="getGroupValue(key)"
              @update:modelValue="(val) => setGroupValue(key, val)"
            />
          </div>
        </div>
      </el-collapse-item>
    </el-collapse>
  </div>

  <!-- int 类型 -->
  <div v-else-if="config.type === 'int'" class="config-item">
    <el-form-item :label="config.name">
      <p v-if="config.description" class="item-description">{{ config.description }}</p>
      <!-- enum 模式 -->
      <el-select
        v-if="isEnum"
        v-model="localValue"
        :placeholder="config.description"
        style="width: 100%"
      >
        <el-option
          v-for="option in enumOptions"
          :key="option"
          :label="option"
          :value="option"
        />
      </el-select>
      <!-- slider 模式 -->
      <el-slider
        v-else-if="isSlider"
        v-model="localValue"
        :min="sliderMin"
        :max="sliderMax"
        :step="sliderStep || 1"
        show-input
      />
      <!-- 数字输入框模式 -->
      <el-input-number
        v-else
        v-model="localValue"
        :placeholder="config.description"
        style="width: 100%"
      />
    </el-form-item>
  </div>

  <!-- float 类型 -->
  <div v-else-if="config.type === 'float'" class="config-item">
    <el-form-item :label="config.name">
      <p v-if="config.description" class="item-description">{{ config.description }}</p>
      <!-- slider 模式 -->
      <el-slider
        v-if="isSlider"
        v-model="localValue"
        :min="sliderMin"
        :max="sliderMax"
        :step="sliderStep || 0.1"
        show-input
      />
      <!-- 数字输入框模式 -->
      <el-input-number
        v-else
        v-model="localValue"
        :precision="2"
        :placeholder="config.description"
        style="width: 100%"
      />
    </el-form-item>
  </div>

  <!-- str 类型 -->
  <div v-else-if="config.type === 'str'" class="config-item">
    <el-form-item :label="config.name">
      <p v-if="config.description" class="item-description">{{ config.description }}</p>
      <!-- enum 模式 -->
      <el-select
        v-if="isEnum"
        v-model="localValue"
        :placeholder="config.description"
        style="width: 100%"
      >
        <el-option
          v-for="option in enumOptions"
          :key="option"
          :label="option"
          :value="option"
        />
      </el-select>
      <!-- 普通输入框模式 -->
      <el-input
        v-else
        v-model="localValue"
        :placeholder="config.description"
      />
    </el-form-item>
  </div>

  <!-- bool 类型 -->
  <div v-else-if="config.type === 'bool'" class="config-item">
    <el-form-item class="bool-form-item">
      <div class="bool-wrapper">
        <span class="bool-label">{{ config.name }}</span>
        <el-switch v-model="localValue" />
      </div>
      <p v-if="config.description" class="item-description">{{ config.description }}</p>
    </el-form-item>
  </div>

  <!-- json 类型：代码编辑器式 textarea -->
  <div v-else-if="config.type === 'json'" class="config-item">
    <el-form-item :label="config.name" :error="jsonError">
      <p v-if="config.description" class="item-description">{{ config.description }}</p>
      <el-input
        v-model="jsonText"
        type="textarea"
        :rows="8"
        :placeholder="config.description || '请输入 JSON 配置'"
        class="json-textarea"
        @blur="handleJsonBlur"
      />
    </el-form-item>
  </div>

  <!-- 未知类型 -->
  <div v-else class="config-item unknown-type">
    <el-alert
      :title="`未知配置类型: ${config.type}`"
      type="warning"
      :closable="false"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, computed, watch, onMounted } from 'vue'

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
  config: ConfigItemDef
  path: string
  modelValue: any
}

const props = defineProps<Props>()
const emit = defineEmits<{
  'update:modelValue': [value: any]
}>()

// 本地值，用于双向绑定
const localValue = computed({
  get: () => props.modelValue,
  set: (value) => emit('update:modelValue', value)
})

// 判断是否为 slider 模式
const isSlider = computed(() => {
  return props.config.extras?.type === 'slider'
})

// 判断是否为 enum 模式
const isEnum = computed(() => {
  return props.config.extras?.type === 'enum'
})

// 获取 enum 选项
const enumOptions = computed(() => {
  return props.config.extras?.options || []
})

// 获取 slider 配置
const sliderMin = computed(() => props.config.extras?.min ?? 0)
const sliderMax = computed(() => props.config.extras?.max ?? 100)
const sliderStep = computed(() => props.config.extras?.step)

// group 类型的展开状态
const activeNames = ref<string[]>([props.path])

// 获取 group 子项的值
function getGroupValue(key: string): any {
  // 确保 modelValue 是对象
  if (typeof props.modelValue === 'object' && props.modelValue !== null && !Array.isArray(props.modelValue)) {
    return props.modelValue[key]
  }
  return undefined
}

// 设置 group 子项的值
function setGroupValue(key: string, value: any) {
  // 确保 modelValue 是对象，如果不是则创建新对象
  let newValue: Record<string, any>
  if (typeof props.modelValue === 'object' && props.modelValue !== null && !Array.isArray(props.modelValue)) {
    newValue = { ...props.modelValue }
  } else {
    newValue = {}
  }
  newValue[key] = value
  emit('update:modelValue', newValue)
}

// ===== json 类型相关 =====

// textarea 中显示的 JSON 字符串（格式化后）
const jsonText = ref('')

// JSON 解析错误信息（为空表示解析成功）
const jsonError = ref('')

/**
 * 将 modelValue 对象序列化为格式化的 JSON 字符串
 * 用于 textarea 显示
 */
function syncJsonTextFromModel() {
  if (props.config.type !== 'json') return
  try {
    if (props.modelValue !== undefined && props.modelValue !== null) {
      jsonText.value = JSON.stringify(props.modelValue, null, 2)
    } else {
      jsonText.value = ''
    }
    jsonError.value = ''
  } catch {
    jsonText.value = ''
    jsonError.value = '无法序列化当前值'
  }
}

/**
 * textarea 失去焦点时，尝试解析 JSON 字符串
 * 解析成功则 emit 解析后的对象，失败则显示错误
 */
function handleJsonBlur() {
  if (props.config.type !== 'json') return

  const trimmed = jsonText.value.trim()
  // 允许空字符串（视为清空配置）
  if (trimmed === '') {
    jsonError.value = ''
    emit('update:modelValue', null)
    return
  }

  try {
    const parsed = JSON.parse(trimmed)
    jsonError.value = ''
    emit('update:modelValue', parsed)
  } catch (e) {
    const message = e instanceof SyntaxError ? e.message : 'JSON 格式错误'
    jsonError.value = message
  }
}

// 组件挂载时，将外部 modelValue 同步到 jsonText
onMounted(() => {
  syncJsonTextFromModel()
})

// 监听外部 modelValue 变化（非 jsonText 自身触发的更新），同步到 jsonText
// 仅在 json 类型时生效
watch(
  () => props.modelValue,
  (newValue) => {
    if (props.config.type !== 'json') return
    try {
      const currentJson = JSON.stringify(newValue, null, 2)
      // 仅当外部值与当前显示不同时才更新（避免与 textarea 自身修改冲突）
      if (currentJson !== jsonText.value) {
        syncJsonTextFromModel()
      }
    } catch {
      syncJsonTextFromModel()
    }
  }
)
</script>

<style scoped lang="scss">
.config-group {
  margin-bottom: 16px;

  :deep(.el-collapse) {
    border: 1px solid #e4e7ed;
    border-radius: 4px;
  }

  :deep(.el-collapse-item__header) {
    padding: 0 16px;
    font-weight: 500;
    background-color: #f5f7fa;
  }

  :deep(.el-collapse-item__content) {
    padding: 16px;
  }
}

.group-description {
  margin: 0 0 12px 0;
  font-size: 13px;
  color: #909399;
}

.group-content {
  padding-left: 8px;
}

.sub-item {
  margin-bottom: 12px;

  &:last-child {
    margin-bottom: 0;
  }
}

.config-item {
  margin-bottom: 16px;

  &:last-child {
    margin-bottom: 0;
  }
}

.item-description {
  margin: 0 0 8px 0;
  font-size: 12px;
  color: #909399;
  line-height: 1.4;
}

// bool 类型样式
.bool-form-item {
  :deep(.el-form-item__content) {
    display: flex;
    flex-direction: column;
    align-items: flex-start;
  }
}

.bool-wrapper {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 4px;
}

.bool-label {
  font-size: 14px;
  color: #606266;
  font-weight: 500;
}

.unknown-type {
  margin: 8px 0;
}

// json 类型：textarea 使用等宽字体
.json-textarea {
  :deep(textarea) {
    font-family: 'Consolas', 'Monaco', 'Courier New', monospace;
    font-size: 13px;
    line-height: 1.6;
    tab-size: 2;
  }
}
</style>
