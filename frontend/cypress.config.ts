import { defineConfig } from 'cypress'

export default defineConfig({
  e2e: {
    // Lokal: ddev-URL bzw. Docker-Compose-URL per CYPRESS_BASE_URL überschreiben
    baseUrl: process.env.CYPRESS_BASE_URL ?? 'http://localhost:8080',
    supportFile: false,
    video: false,
  },
})
