const { rmSync, mkdirSync, cpSync } = require('fs')
const { join } = require('path')

const source = join(__dirname, '..', 'dist')
const target = join(__dirname, '..', '..', 'python-package', 'aiga-bricks', 'aiga_bricks', 'frontend')

console.log(`[copy] Clearing ${target}`)
rmSync(target, { recursive: true, force: true })

console.log(`[copy] Creating ${target}`)
mkdirSync(target, { recursive: true })

console.log(`[copy] Copying ${source} -> ${target}`)
cpSync(source, target, { recursive: true })

console.log('[copy] Done')
