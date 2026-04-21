/**
 * {{game_name}} - Visualizer
 *
 * AIGA Visualizer Module
 * 实现 VisualizerInstance 接口，负责游戏的可视化展示
 */

/**
 * {{class_name}}Visualizer 类
 * 实现 VisualizerInstance 接口
 */
class {{class_name}}Visualizer {
  /**
   * 初始化 Visualizer
   * @param {HTMLElement} container - 容器元素
   * @param {VisualizerContext} context - 上下文对象
   */
  initialize(container, context) {
    this.container = container;
    this.context = context;

    // 创建基础 UI
    this._createUI();

    console.log('{{class_name}}Visualizer initialized', context);
  }

  /**
   * 创建 UI
   * @private
   */
  _createUI() {
    this.container.innerHTML = `
      <div style="padding: 20px; font-family: sans-serif;">
        <h1>{{game_name}}</h1>
        <p>Game Type: ${this.context.gameType}</p>
        <p>Mode: ${this.context.mode}</p>
        <p>Player ID: ${this.context.playerId || 'N/A'}</p>
        <div id="game-state" style="margin-top: 20px; padding: 10px; background: #f0f0f0;">
          <p>Waiting for game state...</p>
        </div>
      </div>
    `;
  }

  /**
   * 响应状态更新
   * @param {boolean} isFull - 是否为全量状态更新
   * @param {any} state - 游戏状态
   * @param {number} version - 状态版本号
   */
  onStateUpdate(isFull, state, version) {
    console.log('State updated:', { isFull, state, version });

    const stateEl = this.container.querySelector('#game-state');
    if (stateEl) {
      stateEl.innerHTML = `
        <p>Version: ${version}</p>
        <pre>${JSON.stringify(state, null, 2)}</pre>
      `;
    }

    // TODO: 实现状态更新后的 UI 刷新逻辑
  }

  /**
   * 处理游戏事件
   * @param {string} eventType - 事件类型
   * @param {any} data - 事件数据
   */
  onGameEvent(eventType, data) {
    console.log('Game event:', eventType, data);

    // TODO: 实现游戏事件处理逻辑
  }

  /**
   * 清理资源
   */
  cleanup() {
    // TODO: 清理事件监听、定时器等资源
    this.container.innerHTML = '';
    console.log('{{class_name}}Visualizer cleaned up');
  }
}

/**
 * 创建 Visualizer 实例
 * AIGA 前端通过此函数创建 Visualizer 实例
 * @returns {VisualizerInstance} Visualizer 实例
 */
function createVisualizer() {
  return new {{class_name}}Visualizer();
}

// 暴露到全局，供 AIGA 前端调用
window.createVisualizer = createVisualizer;

// 导出（如果作为模块使用）
if (typeof module !== 'undefined' && module.exports) {
  module.exports = { {{class_name}}Visualizer, createVisualizer };
}
