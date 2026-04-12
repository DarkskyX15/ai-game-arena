import { defineConfig } from 'vite';
import vue from '@vitejs/plugin-vue';
import { resolve } from 'path';

// https://vitejs.dev/config/
export default defineConfig({
  plugins: [vue()],
  build: {
    lib: {
      entry: resolve(__dirname, 'src/visualizer.ts'),
      name: '{{gameName}}Visualizer',
      fileName: 'visualizer',
      formats: ['es']
    },
    rollupOptions: {
      external: ['vue'],
      output: {
        globals: {
          vue: 'Vue'
        }
      }
    }
    // cssCodeSplit 使用默认值 true，CSS 将输出到单独文件
  }
});
