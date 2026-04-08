/**
 * 猜数字游戏 Visualizer - 原生 Web 实现
 * 使用原生 JavaScript + HTML + CSS，无框架依赖
 */

class GuessNumberVisualizer {
  constructor() {
    this.container = null;
    this.context = null;
    this.gameState = null;
    this.elements = {};
  }

  /**
   * 初始化 Visualizer
   */
  initialize(container, context) {
    this.container = container;
    this.context = context;

    // 创建 UI 结构
    this.createUI();

    // 获取初始状态
    const initialState = context.getState();
    if (initialState.state) {
      this.onStateUpdate(true, initialState.state, initialState.version);
    }

    console.log('[GuessNumber] Visualizer initialized');
  }

  /**
   * 清理资源
   */
  cleanup() {
    if (this.container) {
      this.container.innerHTML = '';
    }
    this.elements = {};
    this.gameState = null;
    console.log('[GuessNumber] Visualizer cleaned up');
  }

  /**
   * 状态更新回调
   */
  onStateUpdate(isFull, state, version) {
    this.gameState = state;
    this.updateUI();
  }

  /**
   * 游戏事件回调
   */
  onGameEvent(eventType, data) {
    console.log(`[GuessNumber] Event: ${eventType}`, data);

    switch (eventType) {
      case 'guess_result':
        this.showGuessResult(data);
        break;
      case 'round_end':
        this.showRoundEnd(data);
        break;
      case 'game_end':
        this.showGameEnd(data);
        break;
      case 'turn_changed':
        this.highlightCurrentPlayer();
        break;
    }
  }

  /**
   * 创建 UI 结构
   */
  createUI() {
    this.container.innerHTML = `
      <div class="guess-number-game">
        <header class="game-header">
          <h1>猜数字 Pro Plus</h1>
          <div class="mode-badge ${this.context.mode}">
            ${this.context.mode === 'player' ? '玩家模式' : '观战模式'}
          </div>
        </header>

        <div class="game-container">
          <!-- 玩家信息栏 -->
          <div class="players-bar" id="players-bar"></div>

          <!-- 游戏进度 -->
          <div class="game-progress">
            <div class="progress-item">
              <span class="label">轮次</span>
              <span class="value" id="round-info">- / -</span>
            </div>
            <div class="progress-item">
              <span class="label">目标胜场</span>
              <span class="value" id="target-wins">-</span>
            </div>
          </div>

          <!-- 游戏主区域 -->
          <div class="round-area" id="round-area">
            <!-- 当前范围显示 -->
            <div class="range-display">
              <div class="range-label">当前范围</div>
              <div class="range-values">
                <span class="range-min" id="range-min">-</span>
                <span class="range-separator">~</span>
                <span class="range-max" id="range-max">-</span>
              </div>
            </div>

            <!-- 剩余次数 -->
            <div class="guesses-info">
              <div class="guesses-remaining">
                <span class="label">剩余次数</span>
                <span class="value" id="guesses-remaining">-</span>
              </div>
              <div class="guesses-used">
                <span class="label">已用次数</span>
                <span class="value" id="guesses-used">-</span>
              </div>
            </div>

            <!-- 猜测输入区 -->
            <div class="guess-input-area" id="guess-input-area" style="display: none;">
              <div class="input-hint">轮到你了！输入你的猜测</div>
              <div class="input-group">
                <input type="number" id="guess-input" placeholder="输入数字" />
                <button id="guess-btn">猜测</button>
              </div>
            </div>

            <!-- 等待提示 -->
            <div class="waiting-hint" id="waiting-hint" style="display: none;">
              <div class="waiting-spinner"></div>
              <p>等待对方猜测...</p>
            </div>

            <!-- 观战提示 -->
            <div class="viewer-hint" id="viewer-hint" style="display: none;">
              <p>观战模式</p>
            </div>
          </div>

          <!-- 猜测历史 -->
          <div class="guess-history" id="guess-history" style="display: none;">
            <h3>猜测历史</h3>
            <div class="history-list" id="history-list"></div>
          </div>

          <!-- 轮次结束 -->
          <div class="round-result" id="round-result" style="display: none;"></div>

          <!-- 游戏结束 -->
          <div class="game-result" id="game-result" style="display: none;"></div>
        </div>
      </div>
    `;

    // 缓存元素引用
    this.elements = {
      playersBar: this.container.querySelector('#players-bar'),
      roundInfo: this.container.querySelector('#round-info'),
      targetWins: this.container.querySelector('#target-wins'),
      rangeMin: this.container.querySelector('#range-min'),
      rangeMax: this.container.querySelector('#range-max'),
      guessesRemaining: this.container.querySelector('#guesses-remaining'),
      guessesUsed: this.container.querySelector('#guesses-used'),
      guessInputArea: this.container.querySelector('#guess-input-area'),
      guessInput: this.container.querySelector('#guess-input'),
      guessBtn: this.container.querySelector('#guess-btn'),
      waitingHint: this.container.querySelector('#waiting-hint'),
      viewerHint: this.container.querySelector('#viewer-hint'),
      guessHistory: this.container.querySelector('#guess-history'),
      historyList: this.container.querySelector('#history-list'),
      roundResult: this.container.querySelector('#round-result'),
      gameResult: this.container.querySelector('#game-result'),
      roundArea: this.container.querySelector('#round-area')
    };

    // 绑定事件
    this.bindEvents();

    // 添加样式
    this.addStyles();
  }

  /**
   * 绑定事件
   */
  bindEvents() {
    const { guessInput, guessBtn } = this.elements;

    if (guessBtn) {
      guessBtn.addEventListener('click', () => this.handleGuess());
    }

    if (guessInput) {
      guessInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') {
          this.handleGuess();
        }
      });
    }
  }

  /**
   * 处理猜测
   */
  handleGuess() {
    const { guessInput } = this.elements;
    const value = parseInt(guessInput.value, 10);

    if (isNaN(value)) {
      alert('请输入有效的数字');
      return;
    }

    const range = this.gameState?.round_state?.current_range;
    if (range && (value < range.min || value > range.max)) {
      alert(`数字必须在 ${range.min} 到 ${range.max} 之间`);
      return;
    }

    // 发送猜测事件
    this.context.sendGameEvent('guess', {
      number: value
    });

    guessInput.value = '';
  }

  /**
   * 更新 UI
   */
  updateUI() {
    if (!this.gameState) return;

    this.updatePlayers();
    this.updateProgress();
    this.updateRoundState();
    this.updateGuessHistory();
    this.updateInputArea();
    this.checkGameEnd();
  }

  /**
   * 更新玩家信息
   */
  updatePlayers() {
    const { playersBar } = this.elements;
    const players = this.gameState.players || [];
    const currentIdx = this.gameState.round_state?.current_player_idx ?? 0;

    playersBar.innerHTML = players.map((player, idx) => `
      <div class="player-card ${player.id === this.context.playerId ? 'is-me' : ''} ${idx === currentIdx ? 'is-current' : ''}">
        <div class="player-name">${player.nickname}</div>
        <div class="player-wins">
          <span class="win-count">${player.wins}</span>
          <span class="win-label">胜场</span>
        </div>
      </div>
    `).join('');
  }

  /**
   * 更新游戏进度
   */
  updateProgress() {
    const { roundInfo, targetWins } = this.elements;
    roundInfo.textContent = `${this.gameState.current_round} / ${this.gameState.total_rounds}`;
    targetWins.textContent = this.gameState.target_wins;
  }

  /**
   * 更新轮次状态
   */
  updateRoundState() {
    const roundState = this.gameState.round_state;
    if (!roundState) return;

    const {
      rangeMin, rangeMax, guessesRemaining, guessesUsed,
      roundArea, roundResult, gameResult
    } = this.elements;

    // 隐藏结果区域
    roundResult.style.display = 'none';
    gameResult.style.display = 'none';
    roundArea.style.display = 'block';

    // 更新范围
    rangeMin.textContent = roundState.current_range.min;
    rangeMax.textContent = roundState.current_range.max;

    // 更新次数
    guessesRemaining.textContent = roundState.guesses_remaining;
    guessesUsed.textContent = roundState.guesses_used;

    // 更新次数样式
    if (roundState.guesses_remaining <= 3) {
      guessesRemaining.classList.add('low');
    } else {
      guessesRemaining.classList.remove('low');
    }
  }

  /**
   * 更新猜测历史
   */
  updateGuessHistory() {
    const { guessHistory, historyList } = this.elements;
    const history = this.gameState.round_state?.guess_history || [];

    if (history.length === 0) {
      guessHistory.style.display = 'none';
      return;
    }

    guessHistory.style.display = 'block';
    historyList.innerHTML = history.map(guess => `
      <div class="history-item ${guess.result}">
        <span class="guess-player">${guess.player_nickname}</span>
        <span class="guess-number">${guess.number}</span>
        <span class="guess-result ${guess.result}">
          ${this.formatResult(guess.result)}
        </span>
      </div>
    `).join('');
  }

  /**
   * 更新输入区域
   */
  updateInputArea() {
    const {
      guessInputArea, waitingHint, viewerHint
    } = this.elements;

    const roundState = this.gameState.round_state;
    if (!roundState) return;

    // 检查是否轮到自己
    const players = this.gameState.players || [];
    const currentPlayer = players[roundState.current_player_idx];
    const isMyTurn = currentPlayer?.id === this.context.playerId;

    // 隐藏所有状态
    guessInputArea.style.display = 'none';
    waitingHint.style.display = 'none';
    viewerHint.style.display = 'none';

    // 根据状态显示对应区域
    if (this.context.mode === 'viewer') {
      viewerHint.style.display = 'block';
    } else if (isMyTurn) {
      guessInputArea.style.display = 'block';
      // 更新输入范围
      const { guessInput } = this.elements;
      guessInput.min = roundState.current_range.min;
      guessInput.max = roundState.current_range.max;
    } else {
      waitingHint.style.display = 'block';
    }
  }

  /**
   * 检查游戏结束
   */
  checkGameEnd() {
    if (this.gameState.status === 'finished') {
      this.showGameEnd(this.gameState.game_result);
    }
  }

  /**
   * 显示猜测结果
   */
  showGuessResult(data) {
    // 结果已经在历史记录中显示
    console.log('Guess result:', data);
  }

  /**
   * 显示轮次结束
   */
  showRoundEnd(data) {
    const { roundResult, roundArea } = this.elements;

    roundArea.style.display = 'none';
    roundResult.style.display = 'block';

    if (data.is_draw) {
      roundResult.innerHTML = `
        <div class="result draw">本轮平局</div>
        <div class="target-reveal">目标数字是: <strong>${data.target_number}</strong></div>
      `;
    } else {
      const isWinner = data.winner_id === this.context.playerId;
      roundResult.innerHTML = `
        <div class="result win">
          🎉 ${isWinner ? '你' : data.winner_nickname} 赢得了本轮！
        </div>
        <div class="target-reveal">目标数字是: <strong>${data.target_number}</strong></div>
      `;
    }
  }

  /**
   * 显示游戏结束
   */
  showGameEnd(data) {
    const { gameResult, roundArea, roundResult } = this.elements;

    roundArea.style.display = 'none';
    roundResult.style.display = 'none';
    gameResult.style.display = 'block';

    if (data.is_draw) {
      gameResult.innerHTML = `
        <div class="result draw">
          <h2>游戏结束 - 平局</h2>
        </div>
        ${this.renderFinalScores(data.final_scores, null)}
      `;
    } else {
      gameResult.innerHTML = `
        <div class="result win">
          <h2>🎉 游戏结束</h2>
          <p class="winner">${data.winner_nickname} 获胜！</p>
        </div>
        ${this.renderFinalScores(data.final_scores, data.winner_id)}
      `;
    }
  }

  /**
   * 渲染最终比分
   */
  renderFinalScores(scores, winnerId) {
    return `
      <div class="final-scores">
        <h3>最终比分</h3>
        <div class="scores-list">
          ${scores.map(score => `
            <div class="score-item ${score.player_id === winnerId ? 'is-winner' : ''}">
              <span class="score-name">${score.nickname}</span>
              <span class="score-value">${score.wins} 胜</span>
            </div>
          `).join('')}
        </div>
      </div>
    `;
  }

  /**
   * 高亮当前玩家
   */
  highlightCurrentPlayer() {
    this.updatePlayers();
  }

  /**
   * 格式化结果
   */
  formatResult(result) {
    const map = {
      'higher': '偏大',
      'lower': '偏小',
      'correct': '正确！'
    };
    return map[result] || result;
  }

  /**
   * 添加样式
   */
  addStyles() {
    const styleId = 'guess-number-styles';
    if (document.getElementById(styleId)) return;

    const style = document.createElement('style');
    style.id = styleId;
    style.textContent = `
      .guess-number-game {
        max-width: 900px;
        margin: 0 auto;
        padding: 20px;
        font-family: system-ui, -apple-system, sans-serif;
      }

      .game-header {
        display: flex;
        justify-content: space-between;
        align-items: center;
        margin-bottom: 20px;
        padding-bottom: 15px;
        border-bottom: 2px solid #e0e0e0;
      }

      .game-header h1 {
        margin: 0;
        color: #333;
        font-size: 24px;
      }

      .mode-badge {
        padding: 6px 12px;
        border-radius: 20px;
        font-size: 14px;
        font-weight: 500;
      }

      .mode-badge.player {
        background: #4caf50;
        color: white;
      }

      .mode-badge.viewer {
        background: #2196f3;
        color: white;
      }

      .game-container {
        display: flex;
        flex-direction: column;
        gap: 20px;
      }

      .players-bar {
        display: flex;
        gap: 15px;
        justify-content: center;
      }

      .player-card {
        flex: 1;
        max-width: 200px;
        padding: 15px;
        background: #f5f5f5;
        border-radius: 12px;
        text-align: center;
        border: 2px solid transparent;
        transition: all 0.3s ease;
      }

      .player-card.is-me {
        background: #e3f2fd;
        border-color: #2196f3;
      }

      .player-card.is-current {
        box-shadow: 0 0 0 3px #ff9800;
      }

      .player-name {
        font-weight: 600;
        font-size: 16px;
        margin-bottom: 8px;
        color: #333;
      }

      .player-wins {
        display: flex;
        align-items: baseline;
        justify-content: center;
        gap: 4px;
      }

      .win-count {
        font-size: 24px;
        font-weight: bold;
        color: #4caf50;
      }

      .win-label {
        font-size: 12px;
        color: #666;
      }

      .game-progress {
        display: flex;
        justify-content: center;
        gap: 30px;
        padding: 15px;
        background: #fafafa;
        border-radius: 8px;
      }

      .progress-item {
        display: flex;
        flex-direction: column;
        align-items: center;
        gap: 4px;
      }

      .progress-item .label {
        font-size: 12px;
        color: #666;
      }

      .progress-item .value {
        font-size: 18px;
        font-weight: 600;
        color: #333;
      }

      .range-display {
        text-align: center;
        padding: 20px;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        border-radius: 16px;
        color: white;
      }

      .range-label {
        font-size: 14px;
        opacity: 0.9;
        margin-bottom: 8px;
      }

      .range-values {
        display: flex;
        align-items: center;
        justify-content: center;
        gap: 15px;
      }

      .range-min, .range-max {
        font-size: 36px;
        font-weight: bold;
      }

      .range-separator {
        font-size: 24px;
        opacity: 0.8;
      }

      .guesses-info {
        display: flex;
        justify-content: center;
        gap: 30px;
      }

      .guesses-remaining, .guesses-used {
        display: flex;
        flex-direction: column;
        align-items: center;
        padding: 15px 25px;
        background: #f5f5f5;
        border-radius: 12px;
      }

      .guesses-remaining .label, .guesses-used .label {
        font-size: 12px;
        color: #666;
        margin-bottom: 4px;
      }

      .guesses-remaining .value {
        font-size: 28px;
        font-weight: bold;
        color: #4caf50;
      }

      .guesses-remaining .value.low {
        color: #f44336;
      }

      .guesses-used .value {
        font-size: 28px;
        font-weight: bold;
        color: #666;
      }

      .guess-input-area {
        padding: 20px;
        background: #e8f5e9;
        border-radius: 12px;
        border: 2px solid #4caf50;
      }

      .input-hint {
        text-align: center;
        font-size: 16px;
        color: #2e7d32;
        margin-bottom: 15px;
        font-weight: 500;
      }

      .input-group {
        display: flex;
        gap: 10px;
        justify-content: center;
      }

      .input-group input {
        width: 120px;
        padding: 12px 16px;
        font-size: 18px;
        border: 2px solid #ddd;
        border-radius: 8px;
        text-align: center;
      }

      .input-group input:focus {
        outline: none;
        border-color: #4caf50;
      }

      .guess-btn {
        padding: 12px 30px;
        font-size: 16px;
        font-weight: 600;
        background: #4caf50;
        color: white;
        border: none;
        border-radius: 8px;
        cursor: pointer;
        transition: all 0.3s;
      }

      .guess-btn:hover {
        background: #45a049;
        transform: translateY(-2px);
      }

      .waiting-hint {
        text-align: center;
        padding: 30px;
        background: #fff3e0;
        border-radius: 12px;
        border: 2px solid #ff9800;
      }

      .waiting-spinner {
        width: 30px;
        height: 30px;
        border: 3px solid #ffe0b2;
        border-top-color: #ff9800;
        border-radius: 50%;
        animation: spin 1s linear infinite;
        margin: 0 auto 10px;
      }

      @keyframes spin {
        to { transform: rotate(360deg); }
      }

      .waiting-hint p {
        color: #e65100;
        margin: 0;
      }

      .viewer-hint {
        text-align: center;
        padding: 30px;
        background: #e3f2fd;
        border-radius: 12px;
        border: 2px solid #2196f3;
      }

      .viewer-hint p {
        color: #1976d2;
        margin: 0;
        font-weight: 500;
      }

      .guess-history {
        padding: 20px;
        background: #fafafa;
        border-radius: 12px;
      }

      .guess-history h3 {
        margin: 0 0 15px 0;
        font-size: 16px;
        color: #333;
      }

      .history-list {
        display: flex;
        flex-direction: column;
        gap: 8px;
      }

      .history-item {
        display: flex;
        align-items: center;
        gap: 15px;
        padding: 10px 15px;
        background: white;
        border-radius: 8px;
        border-left: 4px solid #ddd;
      }

      .history-item.higher {
        border-left-color: #f44336;
      }

      .history-item.lower {
        border-left-color: #2196f3;
      }

      .history-item.correct {
        border-left-color: #4caf50;
        background: #e8f5e9;
      }

      .guess-player {
        font-weight: 500;
        color: #333;
        min-width: 80px;
      }

      .guess-number {
        font-size: 18px;
        font-weight: bold;
        color: #666;
        min-width: 50px;
        text-align: center;
      }

      .guess-result {
        font-size: 14px;
        font-weight: 500;
        padding: 4px 10px;
        border-radius: 4px;
      }

      .guess-result.higher {
        color: #f44336;
        background: #ffebee;
      }

      .guess-result.lower {
        color: #2196f3;
        background: #e3f2fd;
      }

      .guess-result.correct {
        color: #4caf50;
        background: #e8f5e9;
      }

      .round-result {
        text-align: center;
        padding: 20px;
        background: #f3e5f5;
        border-radius: 12px;
        border: 2px solid #9c27b0;
      }

      .round-result .result {
        font-size: 20px;
        font-weight: bold;
        margin-bottom: 10px;
      }

      .round-result .result.draw {
        color: #666;
      }

      .round-result .result.win {
        color: #9c27b0;
      }

      .target-reveal {
        font-size: 16px;
        color: #666;
      }

      .target-reveal strong {
        color: #9c27b0;
        font-size: 24px;
      }

      .game-result {
        text-align: center;
        padding: 30px;
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        border-radius: 16px;
        color: white;
      }

      .game-result h2 {
        margin: 0 0 10px 0;
        font-size: 24px;
      }

      .game-result .winner {
        font-size: 20px;
        margin: 0 0 20px 0;
        opacity: 0.95;
      }

      .final-scores {
        background: rgba(255, 255, 255, 0.15);
        border-radius: 12px;
        padding: 20px;
        margin-top: 20px;
      }

      .final-scores h3 {
        margin: 0 0 15px 0;
        font-size: 16px;
        opacity: 0.9;
      }

      .scores-list {
        display: flex;
        justify-content: center;
        gap: 20px;
      }

      .score-item {
        display: flex;
        flex-direction: column;
        align-items: center;
        gap: 5px;
        padding: 15px 25px;
        background: rgba(255, 255, 255, 0.2);
        border-radius: 8px;
      }

      .score-item.is-winner {
        background: rgba(255, 215, 0, 0.3);
        border: 2px solid #ffd700;
      }

      .score-name {
        font-weight: 500;
      }

      .score-value {
        font-size: 20px;
        font-weight: bold;
      }
    `;

    document.head.appendChild(style);
  }
}

// 暴露全局工厂函数
window.createVisualizer = () => new GuessNumberVisualizer();

// 导出默认类
export default GuessNumberVisualizer;
