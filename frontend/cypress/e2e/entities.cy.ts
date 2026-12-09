const name = `Cypress-Kanal ${Date.now()}`

describe('Listenseiten Turniere, Teams, Kanäle', () => {
  beforeEach(() => {
    cy.visit('/', { onBeforeLoad: (win) => win.localStorage.setItem('juggertube.language', 'de') })
    cy.loginAs('moderator')
  })

  it('legt einen Kanal an, bearbeitet und löscht ihn', () => {
    cy.visit('/channels')
    cy.contains('a', 'Neu anlegen').click()
    cy.get('#field-channels-name').type(name)
    cy.get('#field-channels-channel_link').type('https://www.youtube.com/@cypress')
    cy.contains('button', 'Speichern').click()

    cy.location('pathname').should('eq', '/channels')
    cy.contains('tr', name).contains('a', 'Bearbeiten').click()
    cy.get('#field-channels-name').clear().type(`${name} neu`)
    cy.contains('button', 'Speichern').click()

    cy.on('window:confirm', () => true)
    cy.contains('tr', `${name} neu`).contains('button', 'Löschen').click()
    cy.contains('tr', `${name} neu`).should('not.exist')
  })

  it('meldet doppelte Teamnamen', () => {
    cy.visit('/teams/new')
    cy.get('#field-teams-name').type('Rigor Mortis')
    cy.contains('button', 'Speichern').click()
    cy.contains('.invalid-feedback', 'Ist bereits vergeben.')
  })

  it('sortiert Turniere nach Beginn absteigend', () => {
    cy.visit('/tournaments')
    cy.get('tbody tr').first().should('contain', 'Leipziger Winterturnier')
  })
})
