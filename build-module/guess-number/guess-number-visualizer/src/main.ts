/**
 * HMR 开发模式入口
 *
 * 启动流程：
 * 1. 检查 DevServer 是否处于 HMR 模式（--no-js）
 * 2. 从 DevServer 加载 devtool 前端（index.js + index.css）
 * 3. devtool Vue 应用自动挂载到 #app
 *
 * visualizer.ts 由 index.html 同步加载，提前设置 window.createVisualizer
 */
const DEVSERVER_ORIGIN = 'http://127.0.0.1:8715'

async function init(): Promise<void> {
  let config: { load_js: boolean; game_type: string }
  try {
    const resp = await fetch(`${DEVSERVER_ORIGIN}/api/config`)
    if (!resp.ok) {
      alert(`Cannot connect to DevServer (${DEVSERVER_ORIGIN}). Please confirm it is running.`)
      return
    }
    config = await resp.json()
  } catch {
    alert(`Cannot connect to DevServer (${DEVSERVER_ORIGIN}). Please confirm it is running.`)
    return
  }

  if (config.load_js) {
    alert(
      `DevServer is not in HMR mode (missing --no-js flag).\n` +
      `Please restart DevServer with following command in game module directory:\n` +
      `aiga run --no-js`
    )
    return
  }

  const link = document.createElement('link')
  link.rel = 'stylesheet'
  link.href = '/assets/index.css'
  document.head.appendChild(link)

  const script = document.createElement('script')
  script.type = 'module'
  script.src = '/assets/index.js'
  document.head.appendChild(script)
}

init()
