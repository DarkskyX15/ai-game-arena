import { ref, computed } from 'vue'
import { visualizerApi } from '@/api'
import { visualizerCache } from '@/utils/visualizerCache'
import type { VisualizerInstance, VisualizerContext, VisualizerFile } from '@/types'

export type VisualizerLoadStatus = 'idle' | 'checking' | 'downloading' | 'loading' | 'ready' | 'error'

let _vidCounter = 0

function nextVid(): number {
  _vidCounter += 1
  return _vidCounter
}

/**
 * VisualizerLoader - Visualizer 加载器
 * 
 * 职责：
 * - Visualizer 文件下载和缓存管理
 * - Visualizer 代码执行和实例创建
 * - Visualizer 初始化和生命周期管理
 * - 提供包装后的回调函数供外部注册
 * 
 * 注意：此 composable 专注于 Visualizer 的加载和管理，
 * 不涉及 WebSocket 连接或消息处理
 */
export function useVisualizerLoader() {
  // State
  const status = ref<VisualizerLoadStatus>('idle')
  const progress = ref(0)
  const error = ref<string | null>(null)
  const loadedVisualizer = ref<VisualizerInstance | null>(null)
  const currentGameType = ref<string>('')
  const currentVersion = ref<string>('')
  const containerElement = ref<HTMLElement | null>(null)
  const visualizerContext = ref<VisualizerContext | null>(null)
  const loadedScriptElement = ref<HTMLScriptElement | null>(null)

  // Getters
  const isLoading = computed(() => status.value === 'loading' || status.value === 'downloading')
  const isReady = computed(() => status.value === 'ready')
  const hasError = computed(() => status.value === 'error')

  /**
   * 包装后的回调函数
   * 这些回调可以直接注册到 GameClientCore，无需外部绑定
   * 内部自动处理空值检查和错误捕获
   */
  const callbacks = {
    /**
     * 状态更新回调
     * @param isFull - 是否为全量状态更新
     * @param state - 游戏状态数据
     * @param version - 状态版本号
     */
    onStateUpdate: (isFull: boolean, state: any, version: number): void => {
      if (!loadedVisualizer.value) {
        console.warn('[useVisualizerLoader] onStateUpdate called but no visualizer loaded')
        return
      }
      if (!isReady.value) {
        console.warn('[useVisualizerLoader] onStateUpdate called but visualizer not ready')
        return
      }
      try {
        loadedVisualizer.value.onStateUpdate(isFull, state, version)
      } catch (err) {
        console.error('[useVisualizerLoader] Error in onStateUpdate:', err)
      }
    },

    /**
     * 游戏事件回调
     * @param eventType - 事件类型
     * @param data - 事件数据
     */
    onGameEvent: (eventType: string, data: any): void => {
      if (!loadedVisualizer.value) {
        console.warn('[useVisualizerLoader] onGameEvent called but no visualizer loaded')
        return
      }
      if (!isReady.value) {
        console.warn('[useVisualizerLoader] onGameEvent called but visualizer not ready')
        return
      }
      try {
        loadedVisualizer.value.onGameEvent(eventType, data)
      } catch (err) {
        console.error('[useVisualizerLoader] Error in onGameEvent:', err)
      }
    }
  }

  /**
   * 加载 Visualizer
   * 
   * 流程：
   * 1. 获取服务器版本号
   * 2. 检查本地缓存
   * 3. 如有需要，下载 Visualizer 文件
   * 4. 执行 Visualizer 代码并创建实例
   * 5. 初始化 Visualizer
   * 
   * @param gameType - 游戏类型标识
   * @param container - Visualizer 渲染容器
   * @param context - Visualizer 上下文
   * @returns Visualizer 实例或 null（加载失败时）
   */
  async function loadVisualizer(
    gameType: string,
    container: HTMLElement,
    context: VisualizerContext
  ): Promise<VisualizerInstance | null> {
    
    status.value = 'checking'
    progress.value = 0
    error.value = null
    currentGameType.value = gameType
    containerElement.value = container
    visualizerContext.value = context

    console.log('[useVisualizerLoader] context:', context)

    try {
      // 1. 获取服务器上的版本号
      const versionResponse = await visualizerApi.getVersion(gameType)
      const serverVersion = versionResponse.data.version

      if (typeof serverVersion !== 'string') {
        throw new Error('Invalid version response from server')
      }

      currentVersion.value = serverVersion
      progress.value = 10

      // 2. 检查本地缓存
      const hasCache = await visualizerCache.hasValidCache(gameType, serverVersion)

      if (hasCache) {
        console.log(`[useVisualizerLoader] Using cached visualizer for ${gameType} v${serverVersion}`)
        progress.value = 50
      } else {
        // 3. 下载 Visualizer 文件
        status.value = 'downloading'
        await downloadVisualizer(gameType)
        progress.value = 50
      }

      // 4. 加载并执行 Visualizer
      status.value = 'loading'
      const visualizer = await executeVisualizer(gameType, container, context)

      loadedVisualizer.value = visualizer
      status.value = 'ready'
      progress.value = 100

      console.log(`[useVisualizerLoader] Visualizer for ${gameType} loaded successfully`)
      return visualizer
    } catch (err: any) {
      console.error('[useVisualizerLoader] Failed to load visualizer:', err)
      status.value = 'error'
      error.value = err.message || 'Failed to load visualizer'
      return null
    }
  }

  /**
   * 下载 Visualizer 文件
   * @param gameType - 游戏类型标识
   */
  async function downloadVisualizer(gameType: string): Promise<void> {
    // 获取清单文件
    const manifestResponse = await visualizerApi.getManifest(gameType)
    const manifest = manifestResponse.data

    if (!manifest || !manifest.files) {
      throw new Error('Invalid manifest')
    }

    const files = new Map<string, string>()

    // 只下载 type 以 "visualizer" 开头的文件
    const visualizerFiles = manifest.files.filter((f: VisualizerFile) =>
      f.type.startsWith('visualizer')
    )
    const totalFiles = visualizerFiles.length

    // 下载 Visualizer 文件
    for (let i = 0; i < visualizerFiles.length; i++) {
      const fileEntry = visualizerFiles[i]
      // 使用 hash_name 作为文件路径下载
      const filePath = fileEntry.hash_name
      // 使用 real_path 作为文件键
      const fileKey = fileEntry.real_path
      const fileResponse = await visualizerApi.getFile(filePath)
      const content = fileResponse.data

      if (content !== undefined) {
        files.set(fileKey, content)
      }

      progress.value = 10 + Math.floor((i / totalFiles) * 40)
    }

    // 保存到缓存
    await visualizerCache.set(gameType, currentVersion.value, manifest, files)
    console.log(`[useVisualizerLoader] Downloaded and cached visualizer for ${gameType}`)
  }

  /**
   * 执行 Visualizer 代码
   * 
   * 流程：
   * 1. 从缓存获取代码
   * 2. 创建 Blob URL 并动态加载脚本
   * 3. 调用全局 createVisualizer 函数创建实例
   * 4. 初始化 Visualizer
   * 
   * @param gameType - 游戏类型标识
   * @param container - Visualizer 渲染容器
   * @param visualizerContext - Visualizer 上下文
   * @returns Visualizer 实例
   */
  async function executeVisualizer(
    gameType: string,
    container: HTMLElement,
    visualizerContext: VisualizerContext
  ): Promise<VisualizerInstance> {
    const cache = await visualizerCache.get(gameType)

    if (!cache) {
      throw new Error('Visualizer not found in cache')
    }

    // 获取入口文件
    const manifestFiles = cache.manifest.files || []
    const entryFileEntry = manifestFiles.find((f: any) =>
      f.type === 'visualizer_index'
    )
    const entryFile = entryFileEntry?.real_path || 'index.js'
    const code = cache.files.get(entryFile)

    if (!code) {
      throw new Error(`Entry file ${entryFile} not found`)
    }

    // 创建 Blob URL 并加载
    const blob = new Blob([code], { type: 'application/javascript' })
    const url = URL.createObjectURL(blob)

    try {
      // 动态加载脚本，保存脚本元素引用
      const scriptElement = await loadScript(url)
      loadedScriptElement.value = scriptElement

      // 获取全局的 createVisualizer 函数
      const createVisualizer = (window as any).createVisualizer

      if (typeof createVisualizer !== 'function') {
        throw new Error('Visualizer must expose createVisualizer function globally')
      }

      // 创建 Visualizer 实例
      const instance = createVisualizer() as VisualizerInstance

      // 初始化
      instance.initialize(container, visualizerContext)
      progress.value = 90

      return instance
    } finally {
      // 清理 Blob URL（脚本加载完成后即可释放）
      URL.revokeObjectURL(url)
      // 注意：不在此处删除 window.createVisualizer，因为实例创建后可能还需要用到
      // 统一在 cleanup() 中清理
    }
  }

  /**
   * 加载脚本
   * @param url - 脚本 URL
   * @returns 创建的 script 元素
   */
  function loadScript(url: string): Promise<HTMLScriptElement> {
    return new Promise((resolve, reject) => {
      const script = document.createElement('script')
      script.src = url
      // 添加标记便于识别
      script.dataset.visualizerType = currentGameType.value

      script.onload = () => resolve(script)
      script.onerror = () => reject(new Error('Failed to load script'))
      document.head.appendChild(script)
    })
  }

  /**
   * 手动更新状态（备用方法）
   * 通常状态更新通过 callbacks.onStateUpdate 自动处理
   * @param state - 游戏状态
   */
  function updateState(state: any): void {
    if (!loadedVisualizer.value || !isReady.value) {
      console.warn('[useVisualizerLoader] Cannot update state: visualizer not ready')
      return
    }

    try {
      loadedVisualizer.value.onStateUpdate(true, state, 0)
    } catch (err) {
      console.error('[useVisualizerLoader] Failed to update state:', err)
    }
  }

  /**
   * 清理 Visualizer
   * 
   * 清理流程：
   * 1. 调用 Visualizer 实例的 cleanup 方法
   * 2. 移除加载的 <script> 节点
   * 3. 删除 window 上的 createVisualizer 属性
   * 4. 重置内部状态
   */
  function cleanup(): void {
    const gameType = currentGameType.value

    // 1. 调用 Visualizer 实例的 cleanup
    if (loadedVisualizer.value) {
      try {
        loadedVisualizer.value.cleanup()
        console.log(`[useVisualizerLoader] Visualizer for ${gameType} cleaned up`)
      } catch (err) {
        console.error(`[useVisualizerLoader] Error during visualizer cleanup for ${gameType}:`, err)
      }
      loadedVisualizer.value = null
    }

    // 2. 移除脚本节点
    if (loadedScriptElement.value) {
      try {
        loadedScriptElement.value.remove()
        console.log(`[useVisualizerLoader] Script element for ${gameType} removed`)
      } catch (err) {
        console.error(`[useVisualizerLoader] Error removing script for ${gameType}:`, err)
      }
      loadedScriptElement.value = null
    }

    // 3. 清理全局属性
    if ((window as any).createVisualizer) {
      delete (window as any).createVisualizer
      console.log(`[useVisualizerLoader] Global createVisualizer for ${gameType} removed`)
    }

    // 4. 防御性清理：移除可能遗漏的脚本节点
    const orphanedScripts = document.querySelectorAll(
      `script[data-visualizer-type="${gameType}"]`
    )
    orphanedScripts.forEach(script => {
      console.warn(`[useVisualizerLoader] Removing orphaned script for ${gameType}:`, (script as HTMLScriptElement).src)
      script.remove()
    })

    // 5. 重置内部状态
    containerElement.value = null
    visualizerContext.value = null
    status.value = 'idle'
    progress.value = 0
    error.value = null
    currentGameType.value = ''
    currentVersion.value = '0.0.0'
  }

  /**
   * 强制重新加载
   * 清除缓存后重新加载 Visualizer
   * @param gameType - 游戏类型标识
   * @param container - Visualizer 渲染容器
   * @param context - Visualizer 上下文
   */
  async function reload(
    gameType: string,
    container: HTMLElement,
    context: VisualizerContext
  ): Promise<VisualizerInstance | null> {
    await visualizerCache.clear(gameType)
    cleanup()
    return loadVisualizer(gameType, container, context)
  }

  /**
   * 获取资源文件的 Blob URL
   * @param filename - 文件名（manifest 中的 real_path）
   * @returns Blob URL 或 null
   */
  async function getBlob(filename: string): Promise<string | null> {
    if (!currentGameType.value) {
      console.warn('[useVisualizerLoader] getBlob called but no game type set')
      return null
    }
    return await visualizerCache.getBlobUrl(currentGameType.value, filename)
  }

  return {
    // State
    status,
    progress,
    error,
    loadedVisualizer,
    currentGameType,
    currentVersion,

    // Getters
    isLoading,
    isReady,
    hasError,

    // Callbacks（包装后的回调函数，可直接注册到 GameClientCore）
    callbacks,

    // Actions
    loadVisualizer,
    updateState,
    cleanup,
    reload,
    getBlob,
    nextVid
  }
}
