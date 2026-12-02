/// <reference types="vitest/config" />
import react from '@vitejs/plugin-react';
import tailwindcss from '@tailwindcss/vite';
import { defineConfig } from 'vite';

// https://vite.dev/config/
import path from 'node:path';
import { storybookTest } from '@storybook/addon-vitest/vitest-plugin';
import { playwright } from '@vitest/browser-playwright';
const dirname = import.meta.dirname;

// More info at: https://storybook.js.org/docs/next/writing-tests/integrations/vitest-addon
export default defineConfig({
  plugins: [react(), tailwindcss()],
  // 두 백엔드를 화면과 같은 주소로 넘겨 CORS 없이 부른다
  //   /collector → 1·2단계 수집기(collector/, Flask 127.0.0.1:8766, src/data/api.ts)
  //   /back      → 3~5단계 분석 백엔드(back/ bidkit, FastAPI 127.0.0.1:8765, src/data/back/api.ts)
  server: {
    proxy: {
      '/collector': {
        // 다른 포트의 수집기를 쓰려면 COLLECTOR_TARGET=http://127.0.0.1:8766 npm run dev
        target: process.env.COLLECTOR_TARGET ?? 'http://127.0.0.1:8766',
        changeOrigin: true,
        rewrite: (p) => p.replace(/^\/collector/, ''),
      },
      '/back': {
        // 다른 포트의 분석 백엔드를 쓰려면 BACK_TARGET=http://127.0.0.1:8767 npm run dev
        target: process.env.BACK_TARGET ?? 'http://127.0.0.1:8765',
        changeOrigin: true,
        rewrite: (p) => p.replace(/^\/back/, ''),
      },
    },
  },
  test: {
    projects: [{
      extends: true,
      plugins: [
      // The plugin will run tests for the stories defined in your Storybook config
      // See options at: https://storybook.js.org/docs/next/writing-tests/integrations/vitest-addon#storybooktest
      storybookTest({
        configDir: path.join(dirname, '.storybook')
      })],
      test: {
        name: 'storybook',
        browser: {
          enabled: true,
          headless: true,
          provider: playwright({}),
          instances: [{
            browser: 'chromium'
          }]
        }
      }
    }]
  }
});