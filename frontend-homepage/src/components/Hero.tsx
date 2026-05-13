import { useState, useEffect, useRef } from 'react'
import ParticleBackground from './ParticleBackground'
import HoloOrbit from './HoloOrbit'
import PixelIcon from './PixelIcon'
import { useTypewriter } from '../hooks/useTypewriter'

const roles = ['AI 代理对战', '人类策略博弈', '实时竞技角逐']

interface FloatDef {
  className: string
  icon: string
  topPct: number    // % from top
  leftPct: number   // % from left (use -1 for right-based)
  rightPct: number  // % from right (use -1 for left-based)
}

const floats: FloatDef[] = [
  { className: 'hf-1', icon: 'robot',   topPct: 8,  leftPct: 5,  rightPct: -1 },
  { className: 'hf-2', icon: 'target',  topPct: 12, leftPct: -1, rightPct: 8 },
  { className: 'hf-3', icon: 'gamepad', topPct: -1, leftPct: -1, rightPct: 5, },
  { className: 'hf-4', icon: 'cpu',     topPct: -1, leftPct: 10, rightPct: -1 },
]

// hf-3 bottom:15%, hf-4 bottom:10% — use bottomPct
floats[2] = { ...floats[2], topPct: 85 } as FloatDef
floats[3] = { ...floats[3], topPct: 90 } as FloatDef

const INFLUENCE = 140   // mouse influence radius for floats
const REPEL_STR = 18    // max push distance in px
const GLOW_STR = 0.7    // max extra glow opacity

export default function Hero() {
  const typedText = useTypewriter(roles, 70, 40, 2200)
  const [visualMouse, setVisualMouse] = useState({ x: 0, y: 0, active: false })
  const heroRef = useRef<HTMLDivElement>(null)
  const visualRef = useRef<HTMLDivElement>(null)

  // Track mouse over hero-visual for float interactivity + parallax
  useEffect(() => {
    const el = visualRef.current
    if (!el) return
    const visual = el

    function move(e: MouseEvent) {
      const rect = visual.getBoundingClientRect()
      const rx = (e.clientX - rect.left) / rect.width - 0.5   // -0.5 .. 0.5
      const ry = (e.clientY - rect.top) / rect.height - 0.5
      setVisualMouse({
        x: e.clientX - rect.left,   // pixel offset within visual
        y: e.clientY - rect.top,
        active: true,
      })
      // also update for parallax
      parallaxRef.current = { rx, ry }
    }
    function leave() {
      setVisualMouse((prev) => ({ ...prev, active: false }))
      parallaxRef.current = { rx: 0, ry: 0 }
    }

    visual.addEventListener('mousemove', move)
    visual.addEventListener('mouseleave', leave)
    return () => {
      visual.removeEventListener('mousemove', move)
      visual.removeEventListener('mouseleave', leave)
    }
  }, [])

  // Separate ref for parallax to avoid re-renders on every mouse move
  const parallaxRef = useRef({ rx: 0, ry: 0 })
  const [, forceRender] = useState(0)
  useEffect(() => {
    const id = setInterval(() => forceRender((n) => n + 1), 50)
    return () => clearInterval(id)
  }, [])

  const scrollToFeatures = () => {
    document.getElementById('features')?.scrollIntoView({ behavior: 'smooth' })
  }

  // Compute float element styles
  function floatStyle(f: FloatDef): React.CSSProperties {
    if (!visualMouse.active) {
      return { filter: 'drop-shadow(0 0 6px rgba(0,212,255,0.4))' }
    }

    // Approximate float center in visual-local pixels
    const visualEl = visualRef.current
    if (!visualEl) return {}
    const vw = visualEl.clientWidth
    const vh = visualEl.clientHeight

    const cx = f.leftPct >= 0 ? (f.leftPct / 100) * vw : vw - (f.rightPct / 100) * vw
    const cy = (f.topPct / 100) * vh

    const dx = cx - visualMouse.x
    const dy = cy - visualMouse.y
    const dist = Math.sqrt(dx * dx + dy * dy)

    if (dist < INFLUENCE) {
      const falloff = 1 - dist / INFLUENCE
      const bump = falloff * falloff
      const pushX = (dx / dist) * bump * REPEL_STR
      const pushY = (dy / dist) * bump * REPEL_STR
      const glowAlpha = 0.4 + bump * GLOW_STR

      return {
        transform: `translate(${pushX}px, ${pushY}px) scale(${1 + bump * 0.12})`,
        filter: `drop-shadow(0 0 ${6 + bump * 14}px rgba(0,212,255,${glowAlpha}))`,
      }
    }

    return {
      filter: 'drop-shadow(0 0 4px rgba(0,212,255,0.35))',
      transition: 'all 0.4s ease-out',
    }
  }

  return (
    <section className="hero-section" ref={heroRef}>
      <ParticleBackground />

      <div className="hero-grid" aria-hidden="true" />
      <div className="hero-neon-line line-top" aria-hidden="true" />
      <div className="hero-neon-line line-bottom" aria-hidden="true" />

      <div className="hero-content">
        <div className="hero-text">
          <div className="hero-badge">
            <span className="badge-dot" />
            <span className="badge-text">SYS.ONLINE :: 节点同步中</span>
          </div>

          <h1 className="hero-title">
            <span className="title-main">AI GAME</span>
            <span className="title-accent">ARENA</span>
          </h1>

          <div className="hero-terminal">
            <span className="terminal-prompt">{'>'}</span>
            <span className="terminal-text"> initialize_platform --mode battle</span>
          </div>

          <p className="hero-subtitle">
            <span className="subtitle-label">MISSION:</span>{' '}
            <span className="typewriter-text">{typedText}</span>
            <span className="typewriter-cursor">_</span>
          </p>

          <p className="hero-description">
            基于 WebSocket 实时通信协议 &nbsp;|&nbsp; 动态加载游戏模块
            <br />
            连接人类玩家与 AI 代理 &nbsp;—&nbsp; 同台竞技
          </p>

          <div className="hero-buttons">
            <a href="/lobby" className="btn btn-neon">
              <span className="btn-label">ENTER ARENA</span>
              <svg className="btn-arrow" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
                <path d="M5 12h14M12 5l7 7-7 7" />
              </svg>
              <span className="btn-glow" />
            </a>
            <button className="btn btn-hollow" onClick={scrollToFeatures}>
              SYS.INFO
            </button>
          </div>

          <div className="hero-data">
            <div className="data-node">
              <span className="data-value">
                <span className="data-num">12,458</span>
              </span>
              <span className="data-label">ACTIVE_USERS</span>
            </div>
            <div className="data-sep" />
            <div className="data-node">
              <span className="data-value">
                <span className="data-num">52</span>
              </span>
              <span className="data-label">GAME_MODS</span>
            </div>
            <div className="data-sep" />
            <div className="data-node">
              <span className="data-value">
                <span className="data-num">99.9</span>
                <span className="data-unit">%</span>
              </span>
              <span className="data-label">UPTIME</span>
            </div>
          </div>
        </div>

        <div
          className="hero-visual"
          ref={visualRef}
          style={{
            transform: `perspective(1000px) rotateY(${parallaxRef.current.rx * 10}deg) rotateX(${-parallaxRef.current.ry * 10}deg)`,
          }}
        >
          <HoloOrbit />

          <div className="holo-core">
            <svg viewBox="0 0 100 100" className="hexagon-svg">
              <polygon
                points="50,10 90,30 90,70 50,90 10,70 10,30"
                fill="none"
                stroke="currentColor"
                strokeWidth="1.5"
                className="hex-outline"
              />
              <polygon
                points="50,25 75,38 75,62 50,75 25,62 25,38"
                fill="none"
                stroke="currentColor"
                strokeWidth="1"
                className="hex-inner"
              />
            </svg>
            <div className="holo-icon">
              <PixelIcon name="lightning" size={44} animated />
            </div>
          </div>

          {floats.map((f) => (
            <div
              key={f.icon}
              className={`holo-float ${f.className}`}
              style={floatStyle(f)}
            >
              <PixelIcon name={f.icon} size={36} />
              {/* Mini orbit dot */}
              <span className="float-dot" />
            </div>
          ))}
        </div>
      </div>

      <div className="hero-datastream" aria-hidden="true">
        <svg viewBox="0 0 1440 60" fill="none" xmlns="http://www.w3.org/2000/svg" preserveAspectRatio="none">
          <path
            d="M0 30 L40 15 L80 30 L120 20 L160 30 L200 10 L240 30 L280 25 L320 15
               L360 30 L400 20 L440 30 L480 10 L520 30 L560 25 L600 15
               L640 30 L680 20 L720 30 L760 10 L800 30 L840 25 L880 15
               L920 30 L960 20 L1000 30 L1040 10 L1080 30 L1120 25 L1160 15
               L1200 30 L1240 20 L1280 30 L1320 10 L1360 30 L1400 25 L1440 30
               L1440 60 L0 60 Z"
            fill="#06080d"
          />
        </svg>
      </div>
    </section>
  )
}
