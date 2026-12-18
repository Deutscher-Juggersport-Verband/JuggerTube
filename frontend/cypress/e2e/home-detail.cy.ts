describe('Startseite und Videodetailseite', () => {
  beforeEach(() => {
    cy.visit('/', { onBeforeLoad: (win) => win.localStorage.setItem('juggertube.language', 'de') })
  })

  it('zeigt nur freigegebene Videos, 20 pro Seite, Seite in der URL', () => {
    cy.get('.video-card').should('have.length', 20)
    cy.contains('Kette bauen').should('not.exist') // PENDING
    cy.contains('Jugger im Schnee').should('not.exist') // DECLINED
    cy.contains('button', '2').click()
    cy.location('search').should('eq', '?page=2')
    cy.get('.video-card').should('have.length.at.least', 1)
    cy.go('back')
    cy.location('search').should('eq', '')
  })

  it('filtert nach Team und Kategorie, sortiert, und der Link ist teilbar', () => {
    cy.get('#filter-team').click().type('pink')
    cy.contains('[role=option]', 'Pink Pain').click()
    cy.location('search').should('match', /^\?team_id=\d+$/)
    cy.get('.video-card').should('have.length', 1).and('contain', 'DM 2025 Finale')

    cy.contains('button', 'Filter zurücksetzen').click()
    cy.get('#filter-category').select('training')
    cy.get('#sort').select('recorded_asc')
    cy.location('search').should('eq', '?category=training&sort=recorded_asc')
    cy.get('.video-card').first().should('contain', 'Trainingseinheit 01')
    cy.get('.video-card').last().should('not.contain', 'Trainingseinheit 01')

    cy.visit('/?category=training&sort=recorded_asc')
    cy.get('#filter-category').should('have.value', 'training')
    cy.get('.video-card').first().should('contain', 'Trainingseinheit 01')
  })

  it('filtert nach Kanal über die durchsuchbare Liste', () => {
    cy.get('#filter-channel').click().type('podcast')
    cy.contains('[role=option]', 'Jugger Podcast').click()
    cy.location('search').should('match', /^\?channel_id=\d+$/)
    cy.get('.video-card').should('have.length', 1).and('contain', 'Jugger-Podcast Folge 1')
  })

  it('Detailseite: YouTube eingebettet, andere Plattform nur als Link', () => {
    cy.get('#filter-name').type('DM 2025 Finale{enter}')
    cy.contains('a', 'DM 2025 Finale').click()
    cy.contains('h1', 'DM 2025 Finale')
    cy.get('iframe[src^="https://www.youtube-nocookie.com/embed/"]')
    cy.contains('dd', 'Rigor Mortis')
    cy.contains('Intern').should('not.exist')

    cy.visit('/?name=vimeo')
    cy.contains('a', 'Turnierbericht Leipzig').click()
    cy.get('iframe').should('not.exist')
    cy.contains('a', 'Video ansehen').should('have.attr', 'href', 'https://vimeo.com/123456789')
  })

  it('Consent: ohne Zustimmung nichts von YouTube, Entscheidung bleibt gespeichert', { env: { consent: null } }, () => {
    cy.visit('/')
    cy.get('[role=dialog]').should('contain', 'Cookies und externe Inhalte')
    cy.get('img[src*="ytimg.com"]').should('not.exist')
    cy.contains('button', 'Nur notwendige').click()
    cy.get('[role=dialog]').should('not.exist')

    cy.get('#filter-name').type('DM 2025 Finale{enter}')
    cy.contains('a', 'DM 2025 Finale').click()
    cy.get('iframe').should('not.exist')
    cy.contains('button', 'Video laden').click()
    cy.get('iframe[src^="https://www.youtube-nocookie.com/embed/"]')

    cy.contains('button', 'Cookie-Einstellungen').click()
    cy.contains('button', 'YouTube-Inhalte erlauben').click()
    cy.visit('/')
    cy.get('[role=dialog]').should('not.exist')
    cy.get('img[src*="ytimg.com"]').should('exist')
  })

  it('Gäste sehen ausstehende Videos nicht, MODERATOR schon (mit internen Feldern)', () => {
    cy.loginAs('moderator')
    cy.visit('/pending')
    cy.contains('tr', 'Kette bauen').contains('a', 'Kette bauen').invoke('attr', 'href').should('match', /youtube/)
    cy.request('/api/videos/review?status=pending').then(({ body }) => {
      const id = body.items.find((v: { name: string }) => v.name === 'Kette bauen').id
      cy.visit(`/videos/${id}`)
      cy.contains('Intern')
      cy.contains('dd', 'Ausstehend')
      cy.contains('a', 'Bearbeiten').click()
      cy.location('pathname').should('eq', `/videos/${id}/edit`)
      cy.contains('button', 'Speichern').click()
      cy.location('pathname').should('eq', `/videos/${id}`)

      cy.request('POST', '/api/auth/logout')
      cy.visit(`/videos/${id}`)
      cy.contains('h1', 'Seite nicht gefunden')
    })
  })
})
