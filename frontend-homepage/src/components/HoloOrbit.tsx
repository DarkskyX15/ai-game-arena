import { useEffect, useRef, useCallback } from 'react'

/* ── Orbital particle ── */
interface Orbiter {
  angle: number        // current angle (radians)
  radius: number       // nominal orbit radius
  curRadius: number    // current (perturbed) radius
  speed: number        // base angular speed (rad/s)
  curSpeed: number     // current speed
  rVel: number         // radial velocity (for spring-back)
  energy: number       // 0..1 glow intensity
  hue: number          // hsl hue
  trail: { x: number; y: number }[]  // last N positions
}

const RINGS = [48, 74, 100, 126]   // orbit radii
const SPEEDS = [1.6, 1.1, 0.75, 0.5]  // base angular speeds (rad/s)
const COUNTS = [14, 18, 22, 18]    // particles per ring
const TRAIL_LEN = 5
const MOUSE_R = 140                // influence radius
const SPEED_BOOST = 2.2            // max speed multiplier
const SPRING_K = 8                 // radial spring stiffness
const DAMP = 5                     // radial damping
const ENERGY_DECAY = 2.5           // energy decay rate

export default function HoloOrbit() {
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const orbitersRef = useRef<Orbiter[]>([])
  const mouseRef = useRef({ x: -9999, y: -9999, active: false, cx: 0, cy: 0 })
  const animRef = useRef<number>(0)

  const initOrbiters = useCallback(() => {
    const list: Orbiter[] = []
    for (let r = 0; r < RINGS.length; r++) {
      for (let i = 0; i < COUNTS[r]; i++) {
        const angle = (Math.PI * 2 * i) / COUNTS[r] + Math.random() * 0.3
        list.push({
          angle,
          radius: RINGS[r],
          curRadius: RINGS[r],
          speed: SPEEDS[r],
          curSpeed: SPEEDS[r],
          rVel: 0,
          energy: 0,
          hue: r % 2 === 0 ? 192 : 270, // cyan vs purple
          trail: [],
        })
      }
    }
    orbitersRef.current = list
  }, [])

  useEffect(() => {
    const canvas = canvasRef.current
    if (!canvas) return
    const ctx = canvas.getContext('2d')
    if (!ctx) return

    function resize() {
      const parent = canvas!.parentElement
      if (!parent) return
      const rect = parent.getBoundingClientRect()
      const dpr = window.devicePixelRatio || 1
      canvas!.width = rect.width * dpr
      canvas!.height = rect.height * dpr
      canvas!.style.width = `${rect.width}px`
      canvas!.style.height = `${rect.height}px`
      ctx!.setTransform(dpr, 0, 0, dpr, 0, 0)

      const cx = rect.width / 2
      const cy = rect.height / 2
      mouseRef.current.cx = cx
      mouseRef.current.cy = cy

      if (orbitersRef.current.length === 0) initOrbiters()
    }

    resize()
    window.addEventListener('resize', resize)

    let lastTime = performance.now()

    function animate(time: number) {
      const dt = Math.min((time - lastTime) / 1000, 0.1)
      lastTime = time

      const w = canvas!.width / (window.devicePixelRatio || 1)
      const h = canvas!.height / (window.devicePixelRatio || 1)
      const cx = mouseRef.current.cx
      const cy = mouseRef.current.cy
      const { x: mx, y: my, active } = mouseRef.current
      const orbiters = orbitersRef.current

      // ── Update physics ──
      for (const o of orbiters) {
        // World position
        const wx = cx + Math.cos(o.angle) * o.curRadius
        const wy = cy + Math.sin(o.angle) * o.curRadius

        // Mouse influence
        const mdx = wx - mx
        const mdy = wy - my
        const mdist = Math.sqrt(mdx * mdx + mdy * mdy)

        let targetEnergy = 0
        if (active && mdist < MOUSE_R) {
          const falloff = 1 - mdist / MOUSE_R
          targetEnergy = falloff * falloff
          // push radius outward from mouse
          const nx = mdx / (mdist || 1)
          const ny = mdy / (mdist || 1)
          o.rVel += nx * falloff * 80 * dt
          o.rVel += ny * falloff * 80 * dt
          o.curSpeed = o.speed * (1 + falloff * SPEED_BOOST)
        } else {
          o.curSpeed += (o.speed - o.curSpeed) * 3 * dt
        }

        // Radial spring-back
        const dr = o.radius - o.curRadius
        o.rVel += dr * SPRING_K * dt
        o.rVel *= Math.exp(-DAMP * dt)
        o.curRadius += o.rVel * dt

        // Clamp radius
        o.curRadius = Math.max(o.radius * 0.5, Math.min(o.radius * 1.8, o.curRadius))

        // Advance angle
        o.angle += o.curSpeed * dt
        if (o.angle > Math.PI * 2) o.angle -= Math.PI * 2
        if (o.angle < 0) o.angle += Math.PI * 2

        // Energy smoothing
        o.energy += (targetEnergy - o.energy) * Math.min(ENERGY_DECAY * dt, 1)

        // Update trail
        const newWx = cx + Math.cos(o.angle) * o.curRadius
        const newWy = cy + Math.sin(o.angle) * o.curRadius
        o.trail.push({ x: newWx, y: newWy })
        if (o.trail.length > TRAIL_LEN) o.trail.shift()
      }

      // ── Render ──
      ctx!.clearRect(0, 0, w, h)

      // Ring guides (subtle)
      for (const rad of RINGS) {
        ctx!.beginPath()
        ctx!.arc(cx, cy, rad, 0, Math.PI * 2)
        ctx!.strokeStyle = 'rgba(0, 200, 255, 0.04)'
        ctx!.lineWidth = 0.5
        ctx!.setLineDash([4, 8])
        ctx!.stroke()
        ctx!.setLineDash([])
      }

      // Compute total energy for core glow
      let totalEnergy = 0

      // Draw trails
      for (const o of orbiters) {
        totalEnergy += o.energy
        if (o.trail.length < 2) continue
        for (let i = 1; i < o.trail.length; i++) {
          const a = (i / o.trail.length) * o.energy * 0.5
          if (a < 0.01) continue
          const p0 = o.trail[i - 1]
          const p1 = o.trail[i]
          ctx!.beginPath()
          ctx!.moveTo(p0.x, p0.y)
          ctx!.lineTo(p1.x, p1.y)
          ctx!.strokeStyle = `hsla(${o.hue}, 90%, 65%, ${a})`
          ctx!.lineWidth = 1.2
          ctx!.stroke()
        }
      }

      // Draw particles
      for (const o of orbiters) {
        const wx = cx + Math.cos(o.angle) * o.curRadius
        const wy = cy + Math.sin(o.angle) * o.curRadius
        const baseAlpha = 0.35
        const alpha = baseAlpha + o.energy * 0.65

        // Glow
        const glowR = 3 + o.energy * 6
        const grad = ctx!.createRadialGradient(wx, wy, 0, wx, wy, glowR)
        grad.addColorStop(0, `hsla(${o.hue}, 100%, 85%, ${alpha})`)
        grad.addColorStop(0.3, `hsla(${o.hue}, 90%, 65%, ${alpha * 0.6})`)
        grad.addColorStop(1, `hsla(${o.hue}, 80%, 50%, 0)`)
        ctx!.beginPath()
        ctx!.arc(wx, wy, glowR, 0, Math.PI * 2)
        ctx!.fillStyle = grad
        ctx!.fill()

        // Core dot
        ctx!.beginPath()
        ctx!.arc(wx, wy, 1.2, 0, Math.PI * 2)
        ctx!.fillStyle = `hsla(${o.hue}, 100%, 90%, ${alpha})`
        ctx!.fill()
      }

      // Core pulse
      const avgEnergy = totalEnergy / orbiters.length
      const coreAlpha = 0.25 + avgEnergy * 0.5
      const coreR = 16 + avgEnergy * 12
      const coreGrad = ctx!.createRadialGradient(cx, cy, 0, cx, cy, coreR * 2)
      coreGrad.addColorStop(0, `rgba(0, 230, 255, ${coreAlpha})`)
      coreGrad.addColorStop(0.3, `rgba(0, 180, 255, ${coreAlpha * 0.5})`)
      coreGrad.addColorStop(0.6, `rgba(139, 92, 246, ${coreAlpha * 0.2})`)
      coreGrad.addColorStop(1, 'rgba(0, 0, 0, 0)')
      ctx!.beginPath()
      ctx!.arc(cx, cy, coreR * 2, 0, Math.PI * 2)
      ctx!.fillStyle = coreGrad
      ctx!.fill()

      // Mouse position indicator (subtle crosshair ring)
      if (active) {
        ctx!.beginPath()
        ctx!.arc(mx, my, 6, 0, Math.PI * 2)
        ctx!.strokeStyle = 'rgba(0, 220, 255, 0.3)'
        ctx!.lineWidth = 0.8
        ctx!.stroke()
      }

      animRef.current = requestAnimationFrame(animate)
    }

    animRef.current = requestAnimationFrame(animate)

    function move(e: MouseEvent) {
      const rect = canvas!.getBoundingClientRect()
      mouseRef.current.x = e.clientX - rect.left
      mouseRef.current.y = e.clientY - rect.top
      mouseRef.current.active = true
    }
    function leave() {
      mouseRef.current.active = false
    }

    canvas.addEventListener('mousemove', move)
    canvas.addEventListener('mouseleave', leave)

    return () => {
      cancelAnimationFrame(animRef.current)
      window.removeEventListener('resize', resize)
      canvas.removeEventListener('mousemove', move)
      canvas.removeEventListener('mouseleave', leave)
    }
  }, [initOrbiters])

  return <canvas ref={canvasRef} className="holo-orbit-canvas" aria-hidden="true" />
}
