const unique = Date.now()

function importBody(link: string) {
  return {
    channels: [{ name: `Cypress-Kanal ${unique}`, channel_link: `https://www.youtube.com/@cypress${unique}` }],
    teams: [{ name: 'Rigor Mortis' }],
    videos: [{
      name: `Cypress-Import ${link}`, category: 'highlights', video_link: `https://youtu.be/${link}`,
      upload_date: '2025-07-01', channel_link: `https://www.youtube.com/@cypress${unique}`,
      tournament: { name: 'Bembelcup', start_date: '2025-04-05' },
    }],
  }
}

describe('API-Keys und Massenimport', () => {
  it('MODERATOR erzeugt einen Key, importiert damit und widerruft ihn', () => {
    cy.loginAs('moderator')
    cy.visit('/account')
    cy.contains('h2', 'API-Keys')
    cy.get('#field-api-key-name').type('Cypress-Skript')
    cy.contains('button', 'Key erzeugen').click()
    cy.contains('[role=status]', 'wird nur jetzt angezeigt')

    cy.get('input[aria-label="Neuer API-Key"]').invoke('val').then((value) => {
      const key = String(value)
      expect(key).to.match(/^jt_/)
      cy.request('POST', '/api/auth/logout')
      const auth = { Authorization: `Bearer ${key}` }

      cy.request({ url: '/api/auth/me', headers: auth }).its('body.user.username').should('eq', 'beispiel-moderator')
      cy.request({ method: 'POST', url: '/api/import', headers: auth, body: importBody(`a${unique}`) }).then(({ body }) => {
        expect(body.channels[0].result).to.eq('created')
        expect(body.teams[0].result).to.eq('skipped')
        expect(body.videos[0].result).to.eq('created')
        expect(body.summary).to.deep.eq({ created: 2, skipped: 1, error: 0 })
      })

      // ohne auto_approve: ausstehend
      cy.loginAs('moderator')
      cy.visit('/pending')
      cy.contains('tr', `Cypress-Import a${unique}`).contains('beispiel-moderator')

      cy.visit('/account')
      cy.on('window:confirm', () => true)
      cy.contains('tr', 'Cypress-Skript').contains('button', 'Widerrufen').click()
      cy.contains('tr', 'Cypress-Skript').contains('widerrufen')
      cy.request('POST', '/api/auth/logout')
      cy.request({ url: '/api/auth/me', headers: auth, failOnStatusCode: false }).its('status').should('eq', 401)
    })
  })

  it('ADMIN schaltet auto_approve in der Nutzerverwaltung; Import wird direkt freigegeben', () => {
    cy.loginAs('admin')
    cy.visit('/admin/users')
    cy.contains('tr', 'beispiel-moderator').find('button').contains(/key/i).click()
    cy.get('[role=dialog]').within(() => {
      cy.contains('tr', 'Beispiel-Key').find('[role=switch]').should('not.be.checked').check()
      cy.contains('tr', 'Beispiel-Key').find('[role=switch]').should('be.checked')
    })
    cy.request('POST', '/api/auth/logout')

    const auth = { Authorization: 'Bearer jt_beispiel-moderator-api-key' }
    cy.request({ method: 'POST', url: '/api/import', headers: auth, body: importBody(`b${unique}`) })
      .its('body.videos.0.result').should('eq', 'created')
    cy.visit(`/?name=${encodeURIComponent(`Cypress-Import b${unique}`)}`)
    cy.get('.video-card').should('have.length', 1)
  })

  it('Import ohne Key und mit mehr als 500 Einträgen wird abgelehnt', () => {
    cy.request({ method: 'POST', url: '/api/import', body: importBody('x'), failOnStatusCode: false })
      .its('status').should('eq', 401)
    const teams = Array.from({ length: 501 }, (_, i) => ({ name: `Zu viel ${i}` }))
    cy.request({
      method: 'POST', url: '/api/import', body: { teams }, failOnStatusCode: false,
      headers: { Authorization: 'Bearer jt_beispiel-admin-api-key' },
    }).then(({ status, body }) => {
      expect(status).to.eq(400)
      expect(body.errors[0].code).to.eq('too_many_entries')
    })
  })

  it('Swagger-Dokumentation ist erreichbar', () => {
    cy.request('/api/docs/openapi.json').its('body.paths').should('have.property', '/api/import')
    cy.request('/api/docs/swagger/').its('status').should('eq', 200)
  })
})
