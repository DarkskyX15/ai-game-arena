import { useScrollReveal } from '../hooks/useScrollReveal'
import PixelIcon from './PixelIcon'

interface Feature {
  icon: string
  title: string
  description: string
  gradient: string
}

const features: Feature[] = [
  {
    icon: 'lightning',
    title: '实时对战',
    description: '基于 WebSocket 的实时通信，支持人类玩家、AI 代理和观众实时互动，毫秒级延迟。',
    gradient: 'linear-gradient(135deg, #667eea, #764ba2)',
  },
  {
    icon: 'puzzle',
    title: '模块化设计',
    description: '游戏模块独立开发、热插拔部署，可视化器动态加载，轻松扩展新游戏类型。',
    gradient: 'linear-gradient(135deg, #f093fb, #f5576c)',
  },
  {
    icon: 'robot',
    title: 'AI 代理 SDK',
    description: '提供 Python SDK 与 RESTful API，支持任意语言开发 AI 代理，一键接入对战。',
    gradient: 'linear-gradient(135deg, #4facfe, #00f2fe)',
  },
  {
    icon: 'palette_icon',
    title: '可视化渲染',
    description: '沙箱化 JavaScript 渲染器，每个游戏独立视觉呈现，安全确认后动态执行。',
    gradient: 'linear-gradient(135deg, #43e97b, #38f9d7)',
  },
  {
    icon: 'sync',
    title: '状态同步',
    description: 'JSON Patch 增量同步 + SHA-256 完整性校验，确保所有客户端状态强一致。',
    gradient: 'linear-gradient(135deg, #fa709a, #fee140)',
  },
  {
    icon: 'shield',
    title: '管理后台',
    description: '三级角色体系，完整的用户管理、游戏审计功能，安全运维无死角。',
    gradient: 'linear-gradient(135deg, #a18cd1, #fbc2eb)',
  },
]

export default function Features() {
  const [sectionRef, isVisible] = useScrollReveal<HTMLDivElement>({ threshold: 0.05 })

  return (
    <section id="features" className="features-section" ref={sectionRef}>
      <div className="section-header">
        <span className="section-tag">平台特色</span>
        <h2>为开发者和玩家打造的完整生态</h2>
        <p>六大核心能力，覆盖从开发到运维的全链路</p>
      </div>
      <div className="features-grid">
        {features.map((feature, index) => (
          <FeatureCard
            key={feature.title}
            feature={feature}
            index={index}
            visible={isVisible}
          />
        ))}
      </div>
    </section>
  )
}

function FeatureCard({
  feature,
  index,
  visible,
}: {
  feature: Feature
  index: number
  visible: boolean
}) {
  return (
    <div
      className="feature-card"
      style={{
        animationDelay: `${index * 0.1}s`,
        opacity: visible ? 1 : 0,
        transform: visible ? 'translateY(0)' : 'translateY(40px)',
        transition: `all 0.6s cubic-bezier(0.16, 1, 0.3, 1) ${index * 0.1}s`,
      }}
    >
      <div
        className="feature-icon-wrap"
        style={{ background: feature.gradient }}
      >
        <PixelIcon name={feature.icon} size={42} />
      </div>
      <h3>{feature.title}</h3>
      <p>{feature.description}</p>
      <div className="feature-glow" style={{ background: feature.gradient }} />
    </div>
  )
}
