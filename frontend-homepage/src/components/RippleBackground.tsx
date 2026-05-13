import { useEffect, useRef, useCallback } from 'react'

interface Particle {
  rx: number
  ry: number
  x: number
  y: number
  vx: number
  vy: number
}

const SPACING = 32
const DOT_R = 1
const MOUSE_R = 100
const SPRING = 0.04
const DAMPING = 0.8
const FORCE = 30

export default function RippleBackground() {
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const particlesRef = useRef<Particle[]>([])
  const mouseRef = useRef({ x: -9999, y: -9999, active: false })
  const animRef = useRef<number>(0)

  const initParticles = useCallback(() => {
    const canvas = canvasRef.current
    if (!canvas) return
    const w = canvas.width / (window.devicePixelRatio || 1)
    const h = canvas.height / (window.devicePixelRatio || 1)
    const cols = Math.floor(w / SPACING) + 1
    const rows = Math.floor(h / SPACING) + 1
    const ox = (w - (cols - 1) * SPACING) / 2
    const oy = (h - (rows - 1) * SPACING) / 2

    const existing = particlesRef.current
    const next: Particle[] = []
    for (let r = 0; r < rows; r++) {
      for (let c = 0; c < cols; c++) {
        const rx = ox + c * SPACING
        const ry = oy + r * SPACING
        const old = existing.find(
          (p) => Math.abs(p.rx - rx) < 1 && Math.abs(p.ry - ry) < 1
        )
        next.push(old || { rx, ry, x: rx, y: ry, vx: 0, vy: 0 })
      }
    }
    particlesRef.current = next
  }, [])

  useEffect(() => {
    const canvas = canvasRef.current
    if (!canvas) return
    const ctx = canvas.getContext('2d')
    if (!ctx) return

    function resize() {
      const dpr = window.devicePixelRatio || 1
      canvas!.width = window.innerWidth * dpr
      canvas!.height = window.innerHeight * dpr
      canvas!.style.width = `${window.innerWidth}px`
      canvas!.style.height = `${window.innerHeight}px`
      ctx!.setTransform(dpr, 0, 0, dpr, 0, 0)
      initParticles()
    }

    resize()
    window.addEventListener('resize', resize)
    let lastTime = performance.now()

    function animate(time: number) {
      const dt = Math.min((time - lastTime) / 16.667, 3)
      lastTime = time
      const w = canvas!.width / (window.devicePixelRatio || 1)
      const h = canvas!.height / (window.devicePixelRatio || 1)
      const { x: mx, y: my, active } = mouseRef.current
      const particles = particlesRef.current

      for (let s = 0; s < 2; s++) {
        for (const p of particles) {
          p.vx += (p.rx - p.x) * SPRING * dt
          p.vy += (p.ry - p.y) * SPRING * dt

          if (active) {
            const dx = p.x - mx
            const dy = p.y - my
            const dist = Math.sqrt(dx * dx + dy * dy)
            if (dist < MOUSE_R && dist > 0.1) {
              const falloff = 1 - dist / MOUSE_R
              const strength = falloff * falloff * FORCE * dt
              p.vx += (dx / dist) * strength
              p.vy += (dy / dist) * strength
            }
          }

          p.vx *= Math.pow(DAMPING, dt)
          p.vy *= Math.pow(DAMPING, dt)
          p.x += p.vx * dt / 2
          p.y += p.vy * dt / 2
        }
      }

      ctx!.clearRect(0, 0, w, h)

      for (const p of particles) {
        const disp = Math.sqrt((p.x - p.rx) ** 2 + (p.y - p.ry) ** 2)
        const intensity = Math.min(disp / 12, 1)

        // Cyan glow for displaced particles
        if (intensity > 0.04) {
          ctx!.beginPath()
          ctx!.arc(p.x, p.y, DOT_R + 1.2, 0, Math.PI * 2)
          ctx!.fillStyle = `rgba(0, 220, 255, ${intensity * 0.4})`
          ctx!.fill()
        }

        // Core: subtle cyan dot
        const alpha = 0.06 + intensity * 0.55
        ctx!.beginPath()
        ctx!.arc(p.x, p.y, DOT_R, 0, Math.PI * 2)
        ctx!.fillStyle = `rgba(0, 200, 255, ${alpha})`
        ctx!.fill()
      }

      animRef.current = requestAnimationFrame(animate)
    }

    animRef.current = requestAnimationFrame(animate)

    function move(e: MouseEvent) {
      mouseRef.current = { x: e.clientX, y: e.clientY, active: true }
    }
    function leave() {
      mouseRef.current.active = false
    }

    window.addEventListener('mousemove', move, { passive: true })
    document.addEventListener('mouseleave', leave)

    return () => {
      cancelAnimationFrame(animRef.current)
      window.removeEventListener('resize', resize)
      window.removeEventListener('mousemove', move)
      document.removeEventListener('mouseleave', leave)
    }
  }, [initParticles])

  return <canvas ref={canvasRef} className="ripple-canvas" aria-hidden="true" />
}
