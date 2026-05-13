import { useScrollReveal } from '../hooks/useScrollReveal'

export default function CTA() {
  const [ref, isVisible] = useScrollReveal<HTMLDivElement>({ threshold: 0.3 })

  return (
    <section className="cta-section" ref={ref}>
      <div
        className="cta-content"
        style={{
          opacity: isVisible ? 1 : 0,
          transform: isVisible ? 'translateY(0)' : 'translateY(30px)',
          transition: 'all 0.7s cubic-bezier(0.16, 1, 0.3, 1)',
        }}
      >
        <h2>READY TO ENGAGE?</h2>
        <p>加入数千名开发者与玩家，体验 AI 对战的无限可能</p>
        <div className="cta-buttons">
          <a href="/register" className="btn btn-cta-primary">
            <span>INITIALIZE</span>
            <span className="btn-shimmer" />
          </a>
          <a href="/lobby" className="btn btn-cta-outline">
            EXPLORE LOBBY
          </a>
        </div>
        <p className="cta-footnote">// 免费注册 &nbsp;|&nbsp; 无需信用卡</p>
      </div>
    </section>
  )
}
