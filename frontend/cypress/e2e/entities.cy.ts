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

  it('schaltet den täglichen Import nur bei Links mit Kanal-ID ein', () => {
    const importName = `${name} Import`
    const channelId = `UC${String(Date.now()).padStart(22, '0')}`
    cy.visit('/channels/new')
    cy.get('#field-channels-name').type(importName)
    cy.get('#field-channels-channel_link').type('https://www.youtube.com/@cypress-import')
    cy.get('#field-channels-auto_import').check()
    cy.contains('button', 'Speichern').click()
    cy.contains('.invalid-feedback', 'geht nur mit einem Link der Form')

    cy.get('#field-channels-channel_link').clear().type(`https://www.youtube.com/channel/${channelId}`)
    cy.contains('button', 'Speichern').click()
    cy.location('pathname').should('eq', '/channels')
    cy.request(`/api/channels/auto-import`).its('body.items')
      .should((items: { youtube_channel_id: string }[]) => {
        expect(items.map((c) => c.youtube_channel_id)).to.include(channelId)
      })

    cy.on('window:confirm', () => true)
    cy.visit(`/channels?q=${encodeURIComponent(importName)}`)
    cy.contains('tr', importName).should('contain', 'Ja').contains('button', 'Löschen').click()
    cy.contains('tr', importName).should('not.exist')
  })

  it('meldet doppelte Teamnamen', () => {
    cy.visit('/teams/new')
    cy.get('#field-teams-name').type('Rigor Mortis')
    cy.contains('button', 'Speichern').click()
    cy.contains('.invalid-feedback', 'Ist bereits vergeben.')
  })

  it('pflegt Aliase eines Teams, eine pro Zeile, ohne sie in der Liste zu zeigen', () => {
    const team = `Cypress-Team ${Date.now()}`
    cy.visit('/teams/new')
    cy.get('#field-teams-name').type(team)
    cy.get('#field-teams-aliases').type(`CT{enter}  {enter}Cypress Team{enter}CT`)
    cy.contains('button', 'Speichern').click()

    cy.location('pathname').should('eq', '/teams')
    cy.contains('tr', team).should('not.contain', 'Cypress Team')
    cy.contains('tr', team).contains('a', 'Bearbeiten').click()
    // Leerzeilen und doppelte Aliase sind beim Speichern entfernt
    cy.get('#field-teams-aliases').should('have.value', 'CT\nCypress Team')
  })

  it('zeigt die Aliase der Beispieldaten im Turnierformular', () => {
    cy.visit('/tournaments')
    cy.contains('tr', 'Leipziger Winterturnier').contains('a', 'Bearbeiten').click()
    cy.get('#field-tournaments-aliases').should('have.value', 'Winterturnier')
  })

  it('sortiert Turniere nach Beginn absteigend', () => {
    cy.visit('/tournaments')
    cy.get('tbody tr').first().should('contain', 'Leipziger Winterturnier')
  })
})
