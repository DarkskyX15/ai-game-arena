import { defineConfig } from 'vite'
import { resolve } from 'path'

export default defineConfig({
  build: {
    lib: {
      entry: resolve(__dirname, 'src/visualizer.js'),
      name: 'GuessNumberVisualizer',
      fileName: 'visualizer',
      formats: ['es']
    },
    rollupOptions: {
      output: {
        // 确保 window.createVisualizer 被正确暴露
        intro: 'var globalThis = window;',
      }
    }
  }
})
