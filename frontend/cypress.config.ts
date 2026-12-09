import { defineConfig } from 'cypress'

export default defineConfig({
  e2e: {
    // Lokal: ddev-URL bzw. Docker-Compose-URL per CYPRESS_BASE_URL überschreiben
    baseUrl: process.env.CYPRESS_BASE_URL ?? 'http://localhost:8080',
    video: false,
    env: {
      MAILPIT_URL: process.env.CYPRESS_MAILPIT_URL ?? 'http://localhost:8025',
    },
  },
})
