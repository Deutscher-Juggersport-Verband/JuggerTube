const unique = Date.now()

function chooseOption(field: string, text: string) {
  cy.get(`#field-${field}`).click().type(text)
  cy.contains('[role=option]', text).click()
}

describe('Video einreichen und freigeben', () => {
  beforeEach(() => {
    cy.visit('/', { onBeforeLoad: (win) => win.localStorage.setItem('juggertube.language', 'de') })
  })

  it('USER reicht ein (PENDING), MODERATOR gibt frei', () => {
    const name = `Cypress-Lied ${unique}`
    cy.loginAs('user')
    cy.visit('/submit')
    cy.get('#field-name').type(name)
    cy.get('#field-category').select('song')
    cy.get('#field-video_link').type(`https://www.youtube.com/watch?v=cy${unique}`)
    cy.get('#field-upload_date').type('2025-05-01')
    chooseOption('channel_id', 'Jugger Videos')
    cy.contains('kann das Video noch nicht eingereicht werden') // Hinweis für USER
    cy.contains('button', 'Video einreichen').click()
    cy.contains('[role=status]', 'wurde eingereicht und wird geprüft')

    cy.visit('/account')
    cy.contains('tr', name).contains('Ausstehend')

    cy.request('POST', '/api/auth/logout')
    cy.loginAs('moderator')
    cy.visit('/pending')
    cy.contains('tr', name).within(() => {
      cy.contains('beispiel-user')
      cy.contains('button', 'Freigeben').click()
    })
    cy.contains('tr', name).should('not.exist')

    cy.request('POST', '/api/auth/logout')
    cy.loginAs('user')
    cy.visit('/account')
    cy.contains('tr', name).contains('Freigegeben')
  })

  it('MODERATOR legt ein Spiel mit neuem Team an (direkt freigegeben)', () => {
    const team = `Cypress-Team ${unique}`
    cy.loginAs('moderator')
    cy.visit('/submit')
    cy.get('#field-name').type(`Cypress-Spiel ${unique}`)
    cy.get('#field-category').select('match')
    cy.get('#field-video_link').type(`https://youtu.be/match${unique}`)
    cy.get('#field-upload_date').type('2025-06-20')
    chooseOption('channel_id', 'Jugger Berlin')
    cy.get('#field-game_system').select('stones')
    chooseOption('tournament_id', 'Deutsche Meisterschaft')
    chooseOption('team_one_id', 'Rigor Mortis')

    cy.contains('label', 'Team 2').parent().contains('button', 'Team anlegen').click()
    cy.get('[role=dialog]').within(() => {
      cy.get('input[name=name]').type(team)
      cy.contains('button', 'Speichern').click()
    })
    cy.get('[role=dialog]').should('not.exist')
    cy.get('#field-team_two_id').should('have.value', team)

    cy.contains('button', 'Video einreichen').click()
    cy.contains('[role=status]', 'wurde angelegt und ist freigegeben')
  })

  it('MODERATOR gibt ein abgelehntes Video frei', () => {
    cy.loginAs('moderator')
    cy.visit('/declined')
    cy.contains('h1', 'Abgelehnte Videos')
    cy.contains('tr', 'Jugger im Schnee').within(() => {
      cy.contains('button', 'Ablehnen').should('not.exist')
      cy.contains('button', 'Freigeben').click()
    })
    cy.contains('tr', 'Jugger im Schnee').should('not.exist')
  })

  it('MODERATOR bearbeitet ein ausstehendes Video', () => {
    cy.loginAs('moderator')
    cy.visit('/pending')
    cy.contains('tr', 'Kette bauen').contains('a', 'Bearbeiten').click()
    cy.get('#field-weapon_type').should('have.value', 'chain')
    cy.get('#field-comment').clear().type('Geprüft mit Cypress')
    cy.contains('button', 'Speichern').click()
    cy.location('pathname').should('eq', '/pending')
    cy.contains('tr', 'Kette bauen') // Status bleibt PENDING
  })
})
