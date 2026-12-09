describe('Navigation und Sprache', () => {
  it('zeigt Gästen Anmelden und Registrieren', () => {
    cy.visit('/', { onBeforeLoad: (win) => win.localStorage.setItem('juggertube.language', 'de') })
    cy.contains('nav a', 'Anmelden')
    cy.contains('nav a', 'Registrieren')
  })

  it('speichert die Sprachwahl von Gästen im Browser', () => {
    cy.visit('/', { onBeforeLoad: (win) => win.localStorage.setItem('juggertube.language', 'de') })
    cy.contains('button', 'EN').click()
    cy.contains('nav a', 'Log in')
    cy.reload()
    cy.contains('nav a', 'Log in')
    cy.get('html').should('have.attr', 'lang', 'en')
  })

  it('leitet Gäste von der Kontoseite zum Login und danach zurück', () => {
    cy.readFile('../backend/seed/accounts.example.json').then((accounts) => {
      const user = accounts.find((a: { role: string }) => a.role === 'user')
      cy.visit('/account')
      cy.location('pathname').should('eq', '/login')
      cy.get('#field-login').type(user.username)
      cy.get('#field-password').type(user.password)
      cy.get('form button[type=submit]').click()
      cy.location('pathname').should('eq', '/account')
      cy.get('[data-testid=current-email]').should('have.text', user.email)
    })
  })

  it('zeigt USER keine Moderatoren-Seiten', () => {
    cy.loginAs('user')
    cy.visit('/pending')
    cy.get('h1').should('not.contain', 'Pending').and('not.contain', 'Ausstehende')
  })

  it('zeigt ADMIN die Administration', () => {
    cy.loginAs('admin')
    cy.visit('/admin/users')
    cy.get('[data-testid=avatar-placeholder]').should('be.visible')
    cy.get('nav').contains('button', /Administration/).click()
    cy.get('nav').contains('a', /Nutzerverwaltung|User management/).should('be.visible')
  })
})
