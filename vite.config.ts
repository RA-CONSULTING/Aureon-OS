import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import tailwindcss from '@tailwindcss/vite';

export default defineConfig({
  plugins: [react(), tailwindcss()],
  optimizeDeps: {
    entries: ['index.html'],
  },
  server: {
    host: '0.0.0.0',
    port: 3000,
    allowedHosts: true,
    hmr: false,
    ws: false,
    watch: {
      ignored: [
        '**/.venv/**',
        '**/.pytest_cache/**',
        '**/.mypy_cache/**',
        '**/.ruff_cache/**',
        '**/.aureon_runtime/**',
        '**/frontend/**',
        '**/sources/**',
        '**/imports/**',
        '**/data/**',
        '**/reports/**',
        '**/evidence/**',
        '**/measured/**',
        '**/aureon/**',
        '**/aureon-trading/**',
        '**/archive/**',
        '**/artifacts/**',
        '**/Antarctic research/**',
        '**/VERIFICATION AND VALIDATION/**',
        '**/.playwright-cli/**',
        '**/*.py',
        '**/*.pdf',
      ],
    },
  },
  build: {
    outDir: 'dist',
    emptyOutDir: true,
  },
});
