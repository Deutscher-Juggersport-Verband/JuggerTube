// Der Beispiel-Admin hat Sprache „en“; nach dem Login gilt daher Englisch.
describe('Admin-Seiten', () => {
  beforeEach(() => {
    cy.loginAs('admin')
  })

  it('vergibt Rollen; der einzige Admin kann sich die Rolle nicht entziehen', () => {
    cy.visit('/admin/users')
    cy.contains('h1', 'User management')
    cy.get('select[aria-label="Role of beispiel-user"]').should('have.value', 'user').select('moderator')
    cy.contains('[role=status]', 'beispiel-user now has the role Moderator.')
    cy.request('POST', '/api/auth/logout')
    cy.loginAs('user')
    cy.request('/api/videos/review?status=pending').its('status').should('eq', 200)

    cy.request('POST', '/api/auth/logout')
    cy.loginAs('admin')
    cy.visit('/admin/users')
    cy.get('select[aria-label="Role of beispiel-user"]').select('user')
    cy.contains('[role=status]', 'beispiel-user now has the role User.')

    cy.on('window:confirm', () => true)
    cy.get('select[aria-label="Role of beispiel-admin"]').select('moderator')
    cy.contains('[role=alert]', 'at least one admin')
    cy.get('select[aria-label="Role of beispiel-admin"]').should('have.value', 'admin')
  })

  it('stellt gelöschte Einträge wieder her und lehnt Konflikte ab', () => {
    cy.visit('/admin/deleted')
    cy.contains('[role=tab]', 'Teams').click()
    cy.location('search').should('eq', '?type=teams')

    cy.contains('tr', 'Bremen').contains('button', 'Restore').click()
    cy.contains('[role=alert]', '“Pink Pain” cannot be restored: Name is already used')
    cy.contains('tr', 'Bremen')

    cy.contains('tr', 'Aufgelöste Ritter').contains('button', 'Restore').click()
    cy.contains('[role=status]', '“Aufgelöste Ritter” has been restored.')
    cy.contains('tr', 'Aufgelöste Ritter').should('not.exist')
    cy.visit('/teams')
    cy.contains('td', 'Aufgelöste Ritter')
  })

  it('stellt ein gelöschtes Video und ein Nutzerkonto wieder her', () => {
    cy.visit('/admin/deleted?type=videos')
    cy.contains('tr', 'Doppelt eingereichtes Spiel').contains('button', 'Restore').click()
    cy.contains('[role=status]', 'has been restored')
    cy.visit('/?name=doppelt')
    cy.get('.video-card').should('have.length', 1)

    cy.visit('/admin/deleted?type=users')
    cy.contains('tr', 'beispiel-geloescht').contains('button', 'Restore').click()
    cy.contains('[role=status]', '“beispiel-geloescht” has been restored.')
    cy.visit('/admin/users')
    cy.contains('td', 'beispiel-geloescht')

    // und wieder löschen (Ausgangszustand für weitere Läufe)
    cy.on('window:confirm', () => true)
    cy.get('button[aria-label="Delete beispiel-geloescht"]').click()
    cy.contains('[role=status]', 'The account "beispiel-geloescht" has been deleted.')
    cy.contains('td', 'beispiel-geloescht').should('not.exist')
    cy.visit('/admin/deleted?type=users')
    cy.contains('tr', 'beispiel-geloescht')
  })

  it('lädt den CSV-Export als ZIP herunter', () => {
    cy.visit('/admin/export')
    cy.contains('h1', 'Data export')
    cy.contains('a', 'Download export (ZIP)').should('have.attr', 'href', '/api/admin/export')
    cy.request({ url: '/api/admin/export', encoding: 'binary' }).then((response) => {
      expect(response.status).to.eq(200)
      expect(response.headers['content-type']).to.contain('application/zip')
      expect(response.headers['content-disposition']).to.match(/^attachment; filename="juggertube-export-\d{4}-\d{2}-\d{2}\.zip"$/)
      expect(response.body.slice(0, 2)).to.eq('PK')
    })
  })

  it('ist für MODERATOR gesperrt', () => {
    cy.request('POST', '/api/auth/logout')
    cy.loginAs('moderator')
    cy.visit('/admin/deleted')
    cy.contains('h1', 'Kein Zugriff') // Beispiel-Moderator hat Sprache „de“
    cy.request({ url: '/api/admin/users', failOnStatusCode: false }).its('status').should('eq', 403)
  })
})
