import { ref } from 'vue'
import type { VisualizerObject, VisualizerContext } from './visualizerTypes'
import { FILES_URL } from '@/config/api'
import { useWebSocketStore } from '@/stores/websocket'

// ========== 模块级单例：共享 JS 加载状态 ==========
let _scriptPromise: Promise<void> | null = null
let _refCount = 0

function _isBuildMode(): boolean {
  const wsStore = useWebSocketStore()
  const cfg = wsStore.serverConfig
  if (!cfg) return true
  return cfg.load_js
}

async function ensureScriptLoaded(): Promise<void> {
  if (_scriptPromise) return _scriptPromise

  if (!_isBuildMode()) {
    _scriptPromise = Promise.resolve()
    return _scriptPromise
  }

  _scriptPromise = (async () => {
    const wsStore = useWebSocketStore()
    const entry = wsStore.fileList.find((f) => f.type === 'visualizer_index')
    if (!entry) throw new Error('visualizer_index not found in file list')

    const url = `${FILES_URL}${entry.path}?t=${Date.now()}`
    return new Promise<void>((resolve, reject) => {
      const el = document.createElement('script')
      el.src = url
      el.type = 'text/javascript'
      el.onload = () => {
        if (!((window as any).createVisualizer instanceof Function)) {
          reject(new Error('createVisualizer not found on window'))
        } else {
          resolve()
        }
      }
      el.onerror = () => reject(new Error(`Failed to load: ${url}`))
      document.head.appendChild(el)
    })
  })()

  return _scriptPromise
}

function releaseScript(): void {
  _refCount--
  if (_refCount <= 0) {
    _refCount = 0
    _scriptPromise = null
    if (_isBuildMode() && (window as any).createVisualizer) {
      delete (window as any).createVisualizer
    }
  }
}

// ========== 每个 VisualizerView 独立的实例管理 ==========
export function useVisualizerBridge() {
  const status = ref<'idle' | 'loading' | 'ready' | 'error'>('idle')
  const error = ref<string | null>(null)
  let _instance: VisualizerObject | null = null

  async function load(
    container: HTMLElement,
    context: VisualizerContext
  ): Promise<VisualizerObject | null> {
    status.value = 'loading'
    error.value = null

    try {
      await ensureScriptLoaded()

      _instance = (window as any).createVisualizer() as VisualizerObject
      _instance.initialize(container, context)
      _refCount++

      status.value = 'ready'
      return _instance
    } catch (e: any) {
      status.value = 'error'
      error.value = e.message || 'Unknown error'
      return null
    }
  }

  function getInstance(): VisualizerObject | null {
    return _instance
  }

  function cleanup() {
    if (_instance) {
      try { _instance.cleanup() } catch (e) { /* ignore */ }
      _instance = null
    }
    releaseScript()
    status.value = 'idle'
    error.value = null
  }

  return { status, error, load, getInstance, cleanup }
}
