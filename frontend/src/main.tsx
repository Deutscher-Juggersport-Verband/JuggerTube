import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { I18nextProvider } from 'react-i18next'
import { BrowserRouter } from 'react-router'
import './styles/main.scss'
import App from './App'
import { AuthProvider } from './auth/AuthContext'
import { ConsentProvider } from './consent/ConsentContext'
import { createI18n } from './i18n'

const i18n = createI18n()

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <I18nextProvider i18n={i18n}>
      <BrowserRouter>
        <AuthProvider>
          <ConsentProvider>
            <App />
          </ConsentProvider>
        </AuthProvider>
      </BrowserRouter>
    </I18nextProvider>
  </StrictMode>,
)
