import type { VisualizerInstance, VisualizerContext } from './types'
import { createApp, App } from 'vue'
import AppComponent from './App.vue'

// 模块级：buckshot 样式单例 + 引用计数
let _styleRefCount = 0
let _styleElement: HTMLStyleElement | null = null

class BuckshotVisualizer implements VisualizerInstance {
  private app: App | null = null
  private instanceId: number = 0

  initialize(container: HTMLElement, context: VisualizerContext): void {
    if (this.app) {
      this.cleanup()
    }

    this.instanceId = context.getVID()

    const mountApp = () => {
      this.app = createApp(AppComponent, {
        instanceId: this.instanceId,
        gameType: context.gameType,
        mode: context.mode,
        playerId: context.playerId,
        getState: context.getState,
        sendGameEvent: context.sendGameEvent,
        getBlob: context.getBlob,
      })
      this.app.mount(container)
    }

    // 检查 DOM 中是否已有 buckshot 样式
    const existing = document.querySelector('style[data-viz="buckshot"]') as HTMLStyleElement | null
    if (existing) {
      _styleElement = existing
      _styleRefCount++
      mountApp()
      return
    }

    // 首次加载：通过 getBlob 获取 CSS 文本 → 注入 <style data-viz="buckshot">
    context.getBlob('style.css').then(async url => {
      try {
        if (url) {
          const resp = await fetch(url)
          const css = await resp.text()
          const style = document.createElement('style')
          style.setAttribute('data-viz', 'buckshot')
          style.textContent = css
          document.head.appendChild(style)
          _styleElement = style
        }
      } finally {
        _styleRefCount++
        mountApp()
      }
    }).catch(() => {
      _styleRefCount++
      mountApp()
    })
  }

  cleanup(): void {
    if (this.app) {
      this.app.unmount()
      this.app = null
    }
    _styleRefCount = Math.max(0, _styleRefCount - 1)
    if (_styleRefCount === 0 && _styleElement) {
      _styleElement.remove()
      _styleElement = null
    }
  }

  onStateUpdate(_isFull: boolean, state: any, version: number): void {
    window.dispatchEvent(new CustomEvent(`game-state-update-${this.instanceId}`, {
      detail: { state, version }
    }))
  }

  onGameEvent(eventType: string, data: any): void {
    window.dispatchEvent(new CustomEvent(`game-event-${this.instanceId}`, {
      detail: { eventType, data }
    }))
  }
}

function createVisualizer(): VisualizerInstance {
  return new BuckshotVisualizer()
}

(window as any).createVisualizer = createVisualizer
