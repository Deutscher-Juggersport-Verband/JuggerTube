describe('Auth-API über nginx', () => {
  it('liefert für Gäste keinen User', () => {
    cy.request('/api/auth/me').its('body').should('deep.equal', { user: null })
  })

  it('lehnt einen Login mit falschen Daten mit 401 ab', () => {
    cy.request({
      method: 'POST',
      url: '/api/auth/login',
      body: { login: 'niemand', password: 'falsches-passwort' },
      failOnStatusCode: false,
    }).then((response) => {
      expect(response.status).to.eq(401)
      expect(response.body.errors[0].code).to.eq('invalid_credentials')
    })
  })

  it('verlangt für die Kontoseite einen Login', () => {
    cy.request({ url: '/api/account', failOnStatusCode: false }).its('status').should('eq', 401)
  })
})
