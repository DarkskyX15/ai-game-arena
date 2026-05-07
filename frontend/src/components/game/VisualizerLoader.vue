<template>
  <div class="visualizer-loader">
    <!-- 加载中状态 -->
    <div v-if="isLoading" class="loading-container">
      <el-progress
        :percentage="progress"
        :stroke-width="12"
        :status="progress === 100 ? 'success' : undefined"
        striped
        striped-flow
      />
      <p class="loading-text">{{ loadingText }}</p>
    </div>

    <!-- 错误状态 -->
    <div v-else-if="hasError" class="error-container">
      <el-result
        icon="error"
        title="加载失败"
        :sub-title="error || '无法加载游戏渲染器'"
      >
        <template #extra>
          <el-button type="primary" @click="handleRetry">
            重试
          </el-button>
          <el-button @click="handleReload">
            强制刷新
          </el-button>
        </template>
      </el-result>
    </div>

    <!-- 渲染容器 -->
    <div
      v-show="isReady"
      ref="containerRef"
      class="visualizer-container"
    />
  </div>
</template>

<script setup lang="ts">
import { ref, watch, onMounted, onUnmounted } from 'vue'
import { useVisualizerLoader } from '@/composables/useVisualizerLoader'
import { useGameClientCore, type GameClientStatus } from '@/composables/useGameClientCore'
import { useGameStateStore } from '@/stores/gameState'
import type { VisualizerContext } from '@/types'

/**
 * Props 定义
 */
interface Props {
  /** 游戏类型标识 */
  gameType: string
  /** 游戏房间ID */
  gameId: string
  /** 连接模式：player 玩家 或 viewer 观察者，默认为 viewer */
  mode?: 'player' | 'viewer'
}

const props = withDefaults(defineProps<Props>(), {
  mode: 'viewer'
})

/**
 * Emits 定义
 */
const emit = defineEmits<{
  /** 连接状态变化时触发 */
  (e: 'connection-change', status: GameClientStatus): void
  /** 游戏状态更新时触发 */
  (e: 'state-update', state: any): void
  /** 游戏事件发生时触发 */
  (e: 'game-event', eventType: string, data: any): void
}>()

// DOM 引用
const containerRef = ref<HTMLElement>()

// 加载文本
const loadingText = ref('初始化...')

/**
 * 初始化 composables
 * 
 * useVisualizerLoader: 负责 Visualizer 的加载、缓存、生命周期
 * useGameClientCore: 负责 WebSocket 连接、消息接收与分发
 * useGameStateStore: 负责游戏状态管理
 */
const visualizerLoader = useVisualizerLoader()
const gameClientCore = useGameClientCore()
const gameStateStore = useGameStateStore()

// 解构 visualizerLoader 的状态和方法
const {
  status: visualizerStatus,
  progress,
  error,
  isLoading,
  isReady,
  hasError,
  callbacks: visualizerCallbacks,
  loadVisualizer,
  cleanup: cleanupVisualizer,
  reload,
  nextVid
} = visualizerLoader

// 监听 Visualizer 加载状态变化，更新加载文本
watch(visualizerStatus, (newStatus) => {
  switch (newStatus) {
    case 'idle':
      loadingText.value = '等待中...'
      break
    case 'checking':
      loadingText.value = '检查缓存...'
      break
    case 'downloading':
      loadingText.value = '下载游戏资源...'
      break
    case 'loading':
      loadingText.value = '加载渲染器...'
      break
    case 'ready':
      loadingText.value = '准备就绪'
      break
    case 'error':
      loadingText.value = '加载失败'
      break
  }
})

// 监听连接状态变化，通知父组件
watch(gameClientCore.status, (newStatus) => {
  emit('connection-change', newStatus)
})

/**
 * 加载流程
 * 
 * 步骤：
 * 1. 建立 WebSocket 连接
 * 2. 创建 VisualizerContext
 * 3. 加载并初始化 Visualizer
 * 4. 注册回调函数到 GameClientCore
 * 5. 同步当前状态到 Visualizer
 */
async function load() {
  if (!containerRef.value) {
    console.warn('[VisualizerLoader] Container not ready')
    return
  }

  try {
    // 1. 建立 WebSocket 连接
    await gameClientCore.connect(props.gameId, props.mode)

    // 2. 创建 VisualizerContext
    // 注意：sendGameEvent 使用 gameClientCore 的方法
    const vid = nextVid()
    const context: VisualizerContext = {
      gameId: props.gameId,
      gameType: props.gameType,
      playerId: gameClientCore.playerId.value,
      mode: props.mode,
      getState: () => ({
        state: gameStateStore.currentState,
        version: gameStateStore.stateVersion
      }),
      sendGameEvent: async (eventType: string, data: any) => {
        await gameClientCore.sendGameEvent(eventType, data)
      },
      getBlob: visualizerLoader.getBlob,
      getVID: () => vid
    }

    // 3. 加载 Visualizer
    const visualizer = await loadVisualizer(props.gameType, containerRef.value, context)

    if (visualizer) {
      // 4. 注册回调函数到 GameClientCore
      // 使用 visualizerLoader 暴露的包装后回调，无需手动绑定
      gameClientCore.registerVisualizerCallbacks({
        onStateUpdate: (isFull, state, version) => {
          // 调用 Visualizer 的更新方法
          visualizerCallbacks.onStateUpdate(isFull, state, version)
          // 通知父组件状态更新
          emit('state-update', state)
        },
        onGameEvent: (eventType, data) => {
          // 调用 Visualizer 的事件处理方法
          visualizerCallbacks.onGameEvent(eventType, data)
          // 通知父组件游戏事件
          emit('game-event', eventType, data)
        }
      })

      // 5. 同步当前状态到 Visualizer
      // 如果连接后已经有状态数据，立即同步
      const currentState = gameClientCore.currentGameType.value
      if (currentState) {
        // 注意：这里使用 gameStateStore 获取完整状态更合适
        // 简化处理，实际应从 gameStateStore 获取
        visualizerCallbacks.onStateUpdate(true, currentState, 0)
      }

      // 更新游戏类型
      gameClientCore.setGameType(props.gameType)
    }
  } catch (err) {
    console.error('[VisualizerLoader] Failed to load:', err)
    loadingText.value = '加载失败'
  }
}

/**
 * 重试加载
 */
function handleRetry() {
  // 先断开现有连接
  gameClientCore.disconnect()
  cleanupVisualizer()
  // 重新加载
  load()
}

/**
 * 强制刷新（清除缓存后重新加载）
 */
async function handleReload() {
  if (!containerRef.value) return

  // 断开连接
  gameClientCore.disconnect()

  // 创建 Context
  const vid = nextVid()
  const context: VisualizerContext = {
    gameId: props.gameId,
    gameType: props.gameType,
    playerId: gameClientCore.playerId.value,
    mode: props.mode,
    getState: () => ({
      state: gameClientCore.currentGameType.value,
      version: 0
    }),
    sendGameEvent: async (eventType: string, data: any) => {
      await gameClientCore.sendGameEvent(eventType, data)
    },
    getBlob: visualizerLoader.getBlob,
    getVID: () => vid
  }

  // 强制重新加载
  await reload(props.gameType, containerRef.value, context)
  
  // 重新注册回调
  if (visualizerLoader.loadedVisualizer.value) {
    gameClientCore.registerVisualizerCallbacks({
      onStateUpdate: (isFull, state, version) => {
        visualizerCallbacks.onStateUpdate(isFull, state, version)
        emit('state-update', state)
      },
      onGameEvent: (eventType, data) => {
        visualizerCallbacks.onGameEvent(eventType, data)
        emit('game-event', eventType, data)
      }
    })
  }
}

/**
 * 组件挂载时加载
 */
onMounted(() => {
  load()
})

/**
 * 组件卸载时清理
 * 确保两个 composable 都被正确清理
 */
onUnmounted(() => {
  // 断开连接
  gameClientCore.disconnect()
  // 清理 Visualizer
  cleanupVisualizer()
})
</script>

<style scoped lang="scss">
.visualizer-loader {
  width: 100%;
  height: 100%;
  min-height: 400px;
  position: relative;
}

.loading-container {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  height: 100%;
  padding: 40px;

  .loading-text {
    margin-top: 16px;
    color: #606266;
    font-size: 14px;
  }
}

.error-container {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 100%;
}

.visualizer-container {
  width: 100%;
  height: 100%;
  min-height: 400px;
}
</style>
