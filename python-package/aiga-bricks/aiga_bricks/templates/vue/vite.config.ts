import { defineConfig } from 'vite';
import vue from '@vitejs/plugin-vue';

// https://vitejs.dev/config/
export default defineConfig({
  plugins: [vue()],
  server: {
    proxy: {
      '/api': {
        target: 'http://localhost:8715',
        changeOrigin: true,
        ws: true
      },
      '/assets': {
        target: 'http://localhost:8715',
        changeOrigin: true
      }
    }
  },
  build: {
    lib: {
      entry: 'src/visualizer.ts',
      name: '{{className}}Visualizer',
      fileName: 'visualizer',
      formats: ['iife']
    },
    rollupOptions: {
      // 将 Vue 标记为外部依赖，前端会提供全局 Vue 对象
      external: ['vue'],
      output: {
        globals: {
          vue: 'Vue'
        }
      }
    },
    cssCodeSplit: true
  }
});
