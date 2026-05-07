/**
 * Visualizer 缓存管理器
 *
 * 使用 IndexedDB 缓存 Visualizer 文件，支持版本号机制避免重复下载
 */

const DB_NAME = 'aiga-visualizer-cache'
const DB_VERSION = 1
const STORE_NAME = 'visualizers'

interface CacheEntry {
  gameType: string
  version: string
  manifest: Record<string, any>
  files: Map<string, string> // real_path -> content
  cachedAt: number
}

class VisualizerCache {
  private db: IDBDatabase | null = null
  private memoryCache: Map<string, CacheEntry> = new Map()

  /**
   * 初始化 IndexedDB
   */
  async init(): Promise<void> {
    return new Promise((resolve, reject) => {
      const request = indexedDB.open(DB_NAME, DB_VERSION)

      request.onerror = () => {
        console.error('Failed to open IndexedDB')
        reject(request.error)
      }

      request.onsuccess = () => {
        this.db = request.result
        console.log('Visualizer cache initialized')
        resolve()
      }

      request.onupgradeneeded = (event) => {
        const db = (event.target as IDBOpenDBRequest).result

        // 创建存储对象
        if (!db.objectStoreNames.contains(STORE_NAME)) {
          const store = db.createObjectStore(STORE_NAME, { keyPath: 'gameType' })
          store.createIndex('version', 'version', { unique: false })
          store.createIndex('cachedAt', 'cachedAt', { unique: false })
        }
      }
    })
  }

  /**
   * 获取缓存的 Visualizer
   */
  async get(gameType: string): Promise<CacheEntry | null> {
    // 先检查内存缓存
    if (this.memoryCache.has(gameType)) {
      return this.memoryCache.get(gameType)!
    }

    // 从 IndexedDB 读取
    if (!this.db) {
      await this.init()
    }

    return new Promise((resolve, _reject) => {
      if (!this.db) {
        resolve(null)
        return
      }

      const transaction = this.db.transaction([STORE_NAME], 'readonly')
      const store = transaction.objectStore(STORE_NAME)
      const request = store.get(gameType)

      request.onsuccess = () => {
        const result = request.result
        if (result) {
          // 转换 files 为 Map
          const entry: CacheEntry = {
            ...result,
            files: new Map(Object.entries(result.files || {}))
          }
          // 存入内存缓存
          this.memoryCache.set(gameType, entry)
          resolve(entry)
        } else {
          resolve(null)
        }
      }

      request.onerror = () => {
        console.error('Failed to get from cache:', request.error)
        resolve(null)
      }
    })
  }

  /**
   * 设置缓存
   */
  async set(gameType: string, version: string, manifest: Record<string, any>, files: Map<string, string>): Promise<void> {
    const entry: CacheEntry = {
      gameType,
      version,
      manifest,
      files,
      cachedAt: Date.now()
    }

    // 更新内存缓存
    this.memoryCache.set(gameType, entry)

    // 写入 IndexedDB
    if (!this.db) {
      await this.init()
    }

    return new Promise((resolve, reject) => {
      if (!this.db) {
        resolve()
        return
      }

      const transaction = this.db.transaction([STORE_NAME], 'readwrite')
      const store = transaction.objectStore(STORE_NAME)

      // 转换 files Map 为普通对象
      const data = {
        gameType,
        version,
        manifest,
        files: Object.fromEntries(files),
        cachedAt: entry.cachedAt
      }

      const request = store.put(data)

      request.onsuccess = () => {
        console.log(`Cached visualizer for ${gameType} v${version}`)
        resolve()
      }

      request.onerror = () => {
        console.error('Failed to save to cache:', request.error)
        reject(request.error)
      }
    })
  }

  /**
   * 检查是否有缓存且版本匹配
   */
  async hasValidCache(gameType: string, requiredVersion: string): Promise<boolean> {
    const entry = await this.get(gameType)
    return entry !== null && entry.version === requiredVersion
  }

  /**
   * 获取缓存的版本号
   */
  async getCachedVersion(gameType: string): Promise<string | null> {
    const entry = await this.get(gameType)
    return entry?.version ?? null
  }

  /**
   * 获取文件内容
   */
  async getFile(gameType: string, filePath: string): Promise<string | null> {
    const entry = await this.get(gameType)
    if (!entry) return null

    return entry.files.get(filePath) ?? null
  }

  /**
   * 清除指定游戏的缓存
   */
  async clear(gameType: string): Promise<void> {
    // 清除内存缓存
    this.memoryCache.delete(gameType)

    // 清除 IndexedDB
    if (!this.db) {
      await this.init()
    }

    return new Promise((resolve, reject) => {
      if (!this.db) {
        resolve()
        return
      }

      const transaction = this.db.transaction([STORE_NAME], 'readwrite')
      const store = transaction.objectStore(STORE_NAME)
      const request = store.delete(gameType)

      request.onsuccess = () => {
        console.log(`Cleared cache for ${gameType}`)
        resolve()
      }

      request.onerror = () => {
        console.error('Failed to clear cache:', request.error)
        reject(request.error)
      }
    })
  }

  /**
   * 清除所有缓存
   */
  async clearAll(): Promise<void> {
    // 清除内存缓存
    this.memoryCache.clear()

    // 清除 IndexedDB
    if (!this.db) {
      await this.init()
    }

    return new Promise((resolve, reject) => {
      if (!this.db) {
        resolve()
        return
      }

      const transaction = this.db.transaction([STORE_NAME], 'readwrite')
      const store = transaction.objectStore(STORE_NAME)
      const request = store.clear()

      request.onsuccess = () => {
        console.log('Cleared all visualizer cache')
        resolve()
      }

      request.onerror = () => {
        console.error('Failed to clear all cache:', request.error)
        reject(request.error)
      }
    })
  }

  /**
   * 获取文件内容的 Blob URL
   * @param gameType - 游戏类型
   * @param filePath - 文件路径（real_path）
   * @returns Blob URL 或 null
   */
  async getBlobUrl(gameType: string, filePath: string): Promise<string | null> {
    const entry = await this.get(gameType)
    if (!entry) return null

    const content = entry.files.get(filePath)
    if (!content) return null

    // 根据文件扩展名推断 MIME 类型
    const mimeType = this.getMimeType(filePath)

    // 创建 Blob 和 URL
    const blob = new Blob([content], { type: mimeType })
    return URL.createObjectURL(blob)
  }

  /**
   * 根据文件路径获取 MIME 类型
   */
  private getMimeType(filePath: string): string {
    const ext = filePath.split('.').pop()?.toLowerCase()
    const mimeTypes: Record<string, string> = {
      'js': 'application/javascript',
      'css': 'text/css',
      'json': 'application/json',
      'png': 'image/png',
      'jpg': 'image/jpeg',
      'jpeg': 'image/jpeg',
      'gif': 'image/gif',
      'svg': 'image/svg+xml',
      'woff': 'font/woff',
      'woff2': 'font/woff2',
      'ttf': 'font/ttf',
      'otf': 'font/otf'
    }
    return mimeTypes[ext || ''] || 'application/octet-stream'
  }

  /**
   * 清理过期缓存（保留最近30天的）
   */
  async cleanupExpired(maxAgeDays: number = 30): Promise<void> {
    const maxAge = maxAgeDays * 24 * 60 * 60 * 1000
    const cutoff = Date.now() - maxAge

    if (!this.db) {
      await this.init()
    }

    return new Promise((resolve, reject) => {
      if (!this.db) {
        resolve()
        return
      }

      const transaction = this.db.transaction([STORE_NAME], 'readwrite')
      const store = transaction.objectStore(STORE_NAME)
      const index = store.index('cachedAt')
      const range = IDBKeyRange.upperBound(cutoff)
      const request = index.openCursor(range)

      let deletedCount = 0

      request.onsuccess = () => {
        const cursor = request.result
        if (cursor) {
          const gameType = cursor.value.gameType
          store.delete(gameType)
          this.memoryCache.delete(gameType)
          deletedCount++
          cursor.continue()
        } else {
          console.log(`Cleaned up ${deletedCount} expired cache entries`)
          resolve()
        }
      }

      request.onerror = () => {
        console.error('Failed to cleanup expired cache:', request.error)
        reject(request.error)
      }
    })
  }

  /**
   * 获取缓存统计信息
   */
  async getStats(): Promise<{
    entryCount: number
    entries: Array<{ gameType: string; version: string; cachedAt: number }>
  }> {
    if (!this.db) {
      await this.init()
    }

    return new Promise((resolve, reject) => {
      if (!this.db) {
        resolve({ entryCount: 0, entries: [] })
        return
      }

      const transaction = this.db.transaction([STORE_NAME], 'readonly')
      const store = transaction.objectStore(STORE_NAME)
      const request = store.openCursor()

      const entries: Array<{ gameType: string; version: string; cachedAt: number }> = []

      request.onsuccess = () => {
        const cursor = request.result
        if (cursor) {
          entries.push({
            gameType: cursor.value.gameType,
            version: cursor.value.version,
            cachedAt: cursor.value.cachedAt,
          })
          cursor.continue()
        } else {
          resolve({ entryCount: entries.length, entries })
        }
      }

      request.onerror = () => {
        console.error('Failed to get cache stats:', request.error)
        reject(request.error)
      }
    })
  }
}

// 导出单例
export const visualizerCache = new VisualizerCache()
