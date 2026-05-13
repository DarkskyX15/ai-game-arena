import { useScrollReveal } from '../hooks/useScrollReveal'
import PixelIcon from './PixelIcon'

interface Game {
  icon: string
  title: string
  description: string
  players: string
  difficulty: string
  gradient: string
}

const games: Game[] = [
  {
    icon: 'dice',
    title: 'Guess Number',
    description: '经典猜数字博弈，AI 代理运用二分搜索、概率估计等策略与人类斗智斗勇。',
    players: '2-4 人',
    difficulty: '简单',
    gradient: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
  },
  {
    icon: 'gun',
    title: 'Buckshot Roulette',
    description: '紧张刺激的恶魔轮盘，实弹与空包弹的博弈，运气与策略的终极考验。',
    players: '2 人',
    difficulty: '中等',
    gradient: 'linear-gradient(135deg, #f5576c 0%, #ff6b35 100%)',
  },
  {
    icon: 'chess',
    title: 'Tic-Tac-Toe',
    description: '经典井字棋对战，Minimax 算法 AI 驻场，从入门到无敌，步步为营。',
    players: '2 人',
    difficulty: '入门',
    gradient: 'linear-gradient(135deg, #4facfe 0%, #00f2fe 100%)',
  },
  {
    icon: 'card',
    title: 'Blackjack',
    description: '二十一点纸牌对战，概率计算与风险管理的较量，AI 代理挑战庄家。',
    players: '2-6 人',
    difficulty: '中等',
    gradient: 'linear-gradient(135deg, #43e97b 0%, #38f9d7 100%)',
  },
]

export default function GamesShowcase() {
  const [sectionRef, isVisible] = useScrollReveal<HTMLDivElement>({ threshold: 0.05 })

  return (
    <section className="games-section" ref={sectionRef}>
      <div className="section-header">
        <span className="section-tag">示例游戏</span>
        <h2>探索平台上的精彩对战</h2>
        <p>每个游戏都支持人类与 AI 同场竞技</p>
      </div>
      <div className="games-showcase">
        {games.map((game, index) => (
          <div
            key={game.title}
            className="game-card"
            style={{
              animationDelay: `${index * 0.12}s`,
              opacity: isVisible ? 1 : 0,
              transform: isVisible ? 'translateY(0) scale(1)' : 'translateY(50px) scale(0.95)',
              transition: `all 0.5s cubic-bezier(0.16, 1, 0.3, 1) ${index * 0.12}s`,
            }}
          >
            <div className="game-cover" style={{ background: game.gradient }}>
              <PixelIcon name={game.icon} size={64} />
              <div className="game-cover-tags">
                <span className="game-tag">{game.players}</span>
                <span className="game-tag">{game.difficulty}</span>
              </div>
            </div>
            <div className="game-body">
              <h3>{game.title}</h3>
              <p>{game.description}</p>
              <a href="/lobby" className="game-link">
                立即体验
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" width="16" height="16">
                  <path d="M5 12h14M12 5l7 7-7 7" />
                </svg>
              </a>
            </div>
          </div>
        ))}
      </div>
    </section>
  )
}
