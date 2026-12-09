const unique = Date.now()
const username = `cypress${unique}`
const email = `cypress${unique}@example.org`
const password = 'cypress-passwort-1'

describe('Registrierung, Bestätigung, Login und Passwort-Reset', () => {
  beforeEach(() => {
    // Gast mit deutscher Oberfläche
    cy.visit('/', { onBeforeLoad: (win) => win.localStorage.setItem('juggertube.language', 'de') })
  })

  it('registriert, bestätigt die E-Mail und meldet an', () => {
    cy.visit('/register')
    cy.get('#field-username').type(username)
    cy.get('#field-email').type(email)
    cy.get('#field-password').type(password)
    cy.get('#field-password_confirm').type(password)
    cy.contains('button', 'Registrieren').click()
    cy.contains('Bitte bestätige deine E-Mail-Adresse')

    // vor der Bestätigung kein Login
    cy.visit('/login')
    cy.get('#field-login').type(username)
    cy.get('#field-password').type(password)
    cy.get('form button[type=submit]').click()
    cy.contains('[role=alert]', 'noch nicht bestätigt')

    cy.mailLink(email).then((link) => cy.visit(link))
    cy.contains('Deine E-Mail-Adresse ist bestätigt.')

    cy.visit('/login')
    cy.get('#field-login').type(email)
    cy.get('#field-password').type(password)
    cy.get('form button[type=submit]').click()
    cy.location('pathname').should('eq', '/')
    cy.get('[data-testid=avatar-placeholder]').should('be.visible')
  })

  it('setzt das Passwort per Mail zurück', () => {
    cy.visit('/reset-password')
    cy.get('#field-email').type(email)
    cy.contains('button', 'Link anfordern').click()
    cy.contains('Falls ein Account existiert, wurde eine Mail versendet.')

    cy.mailLink(email).then((link) => {
      expect(link).to.contain('/reset-password?token=')
      cy.visit(link)
    })
    cy.get('#field-password').type('neues-passwort-123')
    cy.get('#field-password_confirm').type('neues-passwort-123')
    cy.contains('button', 'Passwort speichern').click()
    cy.contains('Dein Passwort wurde geändert.')

    cy.request('POST', '/api/auth/login', { login: username, password: 'neues-passwort-123' })
      .its('status').should('eq', 200)
  })
})
