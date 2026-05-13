import { useScrollReveal } from '../hooks/useScrollReveal'
import PixelIcon from './PixelIcon'

interface Tech {
  icon: string
  name: string
  color: string
}

const techs: Tech[] = [
  { icon: 'fastapi', name: 'FastAPI', color: '#009688' },
  { icon: 'react', name: 'React 19', color: '#61dafb' },
  { icon: 'typescript', name: 'TypeScript', color: '#3178c6' },
  { icon: 'python', name: 'Python', color: '#3776ab' },
  { icon: 'websocket', name: 'WebSocket', color: '#ff6b35' },
  { icon: 'sqlite', name: 'SQLite', color: '#003b57' },
]

export default function TechStack() {
  const [ref, isVisible] = useScrollReveal<HTMLDivElement>({ threshold: 0.2 })

  return (
    <section className="tech-section" ref={ref}>
      <div className="section-header">
        <span className="section-tag">技术栈</span>
        <h2>现代技术驱动</h2>
        <p>精选业界主流技术，保证高性能与可维护性</p>
      </div>
      <div className="tech-grid">
        {techs.map((tech, index) => (
          <div
            key={tech.name}
            className="tech-item"
            style={{
              animationDelay: `${index * 0.08}s`,
              opacity: isVisible ? 1 : 0,
              transform: isVisible ? 'translateY(0)' : 'translateY(30px)',
              transition: `all 0.45s cubic-bezier(0.16, 1, 0.3, 1) ${index * 0.08}s`,
            }}
          >
            <div className="tech-logo-ring" style={{ borderColor: tech.color }}>
              <PixelIcon name={tech.icon} size={36} />
            </div>
            <span className="tech-name">{tech.name}</span>
          </div>
        ))}
      </div>
    </section>
  )
}
