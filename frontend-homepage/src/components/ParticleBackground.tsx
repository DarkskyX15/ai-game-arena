import { useEffect, useRef } from 'react'

interface Particle {
  x: number
  y: number
  vx: number
  vy: number
  radius: number
  alpha: number
  hue: number
}

export default function ParticleBackground() {
  const canvasRef = useRef<HTMLCanvasElement>(null)

  useEffect(() => {
    const canvas = canvasRef.current
    if (!canvas) return
    const ctx = canvas.getContext('2d')
    if (!ctx) return

    let animationId: number
    let particles: Particle[] = []
    const COUNT = 70
    const CONNECT = 140
    const MOUSE_R = 110
    let mouseX = -1000
    let mouseY = -1000

    function resize() {
      const parent = canvas!.parentElement!
      canvas!.width = parent.clientWidth
      canvas!.height = parent.clientHeight
    }

    function create() {
      particles = Array.from({ length: COUNT }, () => ({
        x: Math.random() * canvas!.width,
        y: Math.random() * canvas!.height,
        vx: (Math.random() - 0.5) * 0.5,
        vy: (Math.random() - 0.5) * 0.5,
        radius: Math.random() * 1.8 + 0.8,
        alpha: Math.random() * 0.4 + 0.15,
        hue: Math.random() > 0.5 ? 190 : 260, // cyan or purple
      }))
    }

    function animate() {
      ctx!.clearRect(0, 0, canvas!.width, canvas!.height)

      for (let i = 0; i < particles.length; i++) {
        const p = particles[i]
        p.x += p.vx
        p.y += p.vy
        if (p.x < 0 || p.x > canvas!.width) p.vx *= -1
        if (p.y < 0 || p.y > canvas!.height) p.vy *= -1

        const dx = mouseX - p.x
        const dy = mouseY - p.y
        const dist = Math.sqrt(dx * dx + dy * dy)
        if (dist < MOUSE_R) {
          const f = ((MOUSE_R - dist) / MOUSE_R) * 0.025
          p.x -= dx * f
          p.y -= dy * f
        }

        // Glow ring
        ctx!.beginPath()
        ctx!.arc(p.x, p.y, p.radius + 2, 0, Math.PI * 2)
        ctx!.fillStyle = `hsla(${p.hue}, 90%, 65%, ${p.alpha * 0.3})`
        ctx!.fill()

        // Core
        ctx!.beginPath()
        ctx!.arc(p.x, p.y, p.radius, 0, Math.PI * 2)
        ctx!.fillStyle = `hsla(${p.hue}, 100%, 80%, ${p.alpha})`
        ctx!.fill()

        // Connections
        for (let j = i + 1; j < particles.length; j++) {
          const p2 = particles[j]
          const d2 = p.x - p2.x
          const d3 = p.y - p2.y
          const d = Math.sqrt(d2 * d2 + d3 * d3)
          if (d < CONNECT) {
            const a = (1 - d / CONNECT) * 0.12
            ctx!.beginPath()
            ctx!.moveTo(p.x, p.y)
            ctx!.lineTo(p2.x, p2.y)
            ctx!.strokeStyle = `hsla(${(p.hue + p2.hue) / 2}, 80%, 60%, ${a})`
            ctx!.lineWidth = 0.5
            ctx!.stroke()
          }
        }
      }

      animationId = requestAnimationFrame(animate)
    }

    resize()
    create()
    animate()

    function move(e: MouseEvent) {
      const r = canvas!.getBoundingClientRect()
      mouseX = e.clientX - r.left
      mouseY = e.clientY - r.top
    }
    function leave() {
      mouseX = -1000
      mouseY = -1000
    }

    window.addEventListener('resize', resize)
    canvas.addEventListener('mousemove', move)
    canvas.addEventListener('mouseleave', leave)

    return () => {
      cancelAnimationFrame(animationId)
      window.removeEventListener('resize', resize)
      canvas.removeEventListener('mousemove', move)
      canvas.removeEventListener('mouseleave', leave)
    }
  }, [])

  return <canvas ref={canvasRef} className="particle-canvas" aria-hidden="true" />
}
