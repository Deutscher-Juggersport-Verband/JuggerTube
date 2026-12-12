/// <reference types="cypress" />

interface Account {
  role: 'user' | 'moderator' | 'admin'
  username: string
  email: string
  password: string
}

declare global {
  // eslint-disable-next-line @typescript-eslint/no-namespace
  namespace Cypress {
    interface Chainable {
      /** Beispiel-Account (backend/seed/accounts.example.json) per API einloggen */
      loginAs(role: Account['role']): Chainable<Account>
      /** Link aus der neuesten Mail an diese Adresse (Mailpit) */
      mailLink(to: string): Chainable<string>
    }
  }
}

// Consent-Banner standardmäßig vorab beantworten (YouTube erlaubt), damit er keine Elemente verdeckt.
// Tests zum Banner selbst setzen `{ env: { consent: null } }` (keine Entscheidung) oder `false`.
Cypress.on('window:before:load', (win) => {
  const consent = Cypress.env('consent')
  if (consent === null) return
  win.localStorage.setItem('jt-consent', JSON.stringify({
    version: 1, youtube: consent !== false, decidedAt: new Date().toISOString(),
  }))
})

Cypress.Commands.add('loginAs', (role) => {
  return cy.readFile<Account[]>('../backend/seed/accounts.example.json').then((accounts) => {
    const account = accounts.find((a) => a.role === role)!
    return cy
      .request('POST', '/api/auth/login', { login: account.username, password: account.password })
      .then(() => account)
  })
})

Cypress.Commands.add('mailLink', (to) => {
  const mailpit = Cypress.env('MAILPIT_URL') ?? 'http://localhost:8025'
  const find = (attempt = 0): Cypress.Chainable<string> =>
    cy.request(`${mailpit}/api/v1/search?query=${encodeURIComponent(`to:"${to}"`)}`).then((res) => {
      const messages = res.body.messages as { ID: string }[]
      if (messages.length === 0) {
        if (attempt > 20) throw new Error(`Keine Mail an ${to}`)
        return cy.wait(250).then(() => find(attempt + 1))
      }
      return cy.request(`${mailpit}/api/v1/message/${messages[0].ID}`).then((msg) => {
        const match = (msg.body.Text as string).match(/https?:\/\/\S+token=[\w-]+/)
        if (!match) throw new Error('Kein Link in der Mail')
        // nur Pfad + Query verwenden, damit der Test unabhängig von APP_BASE_URL ist
        const url = new URL(match[0])
        return url.pathname + url.search
      })
    })
  return find()
})

export {}
