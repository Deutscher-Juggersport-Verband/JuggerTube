describe('Smoke-Test', () => {
  it('liefert das Frontend unter /', () => {
    cy.visit('/')
    cy.contains('h1', 'Juggertube')
  })

  it('leitet /api an das Backend weiter', () => {
    cy.request('/api/health').its('body').should('deep.equal', { status: 'ok' })
  })
})
