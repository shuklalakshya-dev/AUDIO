import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

// https://vitejs.dev/config/
export default defineConfig({
    plugins: [react()],
    server: {
        proxy: {
            '/detect': 'http://localhost:8000',
            '/status': 'http://localhost:8000',
            '/uploads': 'http://localhost:8000',
        }
    }
})
