import { useState, useEffect, useRef } from 'react'

export function useCountUp(
  end: number,
  duration = 2000,
  start = 0,
  trigger: boolean
) {
  const [count, setCount] = useState(start)
  const frameRef = useRef<number>(0)

  useEffect(() => {
    if (!trigger) return

    const startTime = performance.now()

    const animate = (currentTime: number) => {
      const elapsed = currentTime - startTime
      const progress = Math.min(elapsed / duration, 1)
      // ease-out quad
      const eased = 1 - (1 - progress) * (1 - progress)
      setCount(Math.floor(start + (end - start) * eased))

      if (progress < 1) {
        frameRef.current = requestAnimationFrame(animate)
      }
    }

    frameRef.current = requestAnimationFrame(animate)
    return () => cancelAnimationFrame(frameRef.current)
  }, [end, duration, start, trigger])

  return count
}
