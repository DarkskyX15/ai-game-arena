import { pixelIcons, type PixelIconDef } from '../data/pixelIcons'

interface PixelIconProps {
  name: string
  size?: number
  className?: string
  animated?: boolean
}

const PX = 3 // each "pixel" is 3x3 CSS px
const GRID = 10 // 10x10 grid

function buildBoxShadow(grid: number[][], palette: string[]): string {
  const shadows: string[] = []
  for (let y = 0; y < GRID; y++) {
    for (let x = 0; x < GRID; x++) {
      const v = grid[y]?.[x]
      if (v && palette[v]) {
        shadows.push(`${x * PX}px ${y * PX}px 0 ${PX}px ${palette[v]}`)
      }
    }
  }
  return shadows.join(', ')
}

export default function PixelIcon({
  name,
  size = 48,
  className = '',
  animated = false,
}: PixelIconProps) {
  const def: PixelIconDef | undefined = pixelIcons[name]
  if (!def) return null

  const shadow = buildBoxShadow(def.grid, def.palette)
  const totalPx = GRID * PX
  const scale = size / totalPx

  return (
    <span
      className={`pixel-icon ${animated ? 'pixel-icon--animated' : ''} ${className}`}
      style={{
        width: `${totalPx}px`,
        height: `${totalPx}px`,
        transform: `scale(${scale})`,
        transformOrigin: 'top left',
        display: 'inline-block',
        position: 'relative',
      }}
      aria-hidden="true"
    >
      <span
        style={{
          display: 'block',
          width: '0',
          height: '0',
          boxShadow: shadow,
          position: 'absolute',
          top: 0,
          left: 0,
        }}
      />
    </span>
  )
}
