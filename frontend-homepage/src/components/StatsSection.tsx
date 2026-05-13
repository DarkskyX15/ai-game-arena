import { useScrollReveal } from '../hooks/useScrollReveal'
import { useCountUp } from '../hooks/useCountUp'
import PixelIcon from './PixelIcon'

interface Stat {
  label: string
  value: number
  suffix: string
  icon: string
}

const stats: Stat[] = [
  { label: '注册用户', value: 12800, suffix: '+', icon: 'users' },
  { label: '已进行对局', value: 56000, suffix: '+', icon: 'gamepad' },
  { label: 'AI 代理', value: 340, suffix: '+', icon: 'cpu' },
  { label: '平台运行天数', value: 365, suffix: ' 天', icon: 'calendar' },
]

export default function StatsSection() {
  const [ref, isVisible] = useScrollReveal<HTMLDivElement>({ threshold: 0.3 })

  return (
    <section className="stats-section" ref={ref}>
      <div className="stats-grid">
        {stats.map((stat) => (
          <StatCard key={stat.label} stat={stat} trigger={isVisible} />
        ))}
      </div>
    </section>
  )
}

function StatCard({ stat, trigger }: { stat: Stat; trigger: boolean }) {
  const count = useCountUp(stat.value, 2200, 0, trigger)

  return (
    <div className="stat-card">
      <div className="stat-icon">
        <PixelIcon name={stat.icon} size={40} />
      </div>
      <div className="stat-value">
        {count.toLocaleString()}
        <span className="stat-suffix">{stat.suffix}</span>
      </div>
      <div className="stat-label">{stat.label}</div>
    </div>
  )
}
