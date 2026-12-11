import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { I18nextProvider } from 'react-i18next'
import { createI18n } from '../i18n'
import SearchableSelect from './SearchableSelect'

const options = [
  { value: 1, label: 'Pink Pain' },
  { value: 2, label: 'Rigor Mortis' },
  { value: 3, label: 'Pinguine' },
]

function renderSelect(onChange = vi.fn(), value: number | null = null) {
  render(
    <I18nextProvider i18n={createI18n('de')}>
      <SearchableSelect id="s" label="Team" options={options} value={value} onChange={onChange} />
    </I18nextProvider>,
  )
  return onChange
}

describe('SearchableSelect', () => {
  it('filtert beim Tippen (Groß-/Kleinschreibung egal)', async () => {
    renderSelect()
    await userEvent.type(screen.getByRole('combobox'), 'PIN')
    expect(screen.getAllByRole('option').map((o) => o.textContent)).toEqual(['Pink Pain', 'Pinguine'])
  })

  it('wählt per Klick und per Tastatur', async () => {
    const onChange = renderSelect()
    await userEvent.type(screen.getByRole('combobox'), 'rig')
    await userEvent.click(screen.getByRole('option', { name: 'Rigor Mortis' }))
    expect(onChange).toHaveBeenLastCalledWith(2)

    await userEvent.type(screen.getByRole('combobox'), 'pin{ArrowDown}{Enter}')
    expect(onChange).toHaveBeenLastCalledWith(3)
  })

  it('zeigt die Auswahl und kann sie entfernen', async () => {
    const onChange = renderSelect(vi.fn(), 1)
    expect(screen.getByRole('combobox')).toHaveValue('Pink Pain')
    await userEvent.click(screen.getByRole('button', { name: 'Auswahl entfernen' }))
    expect(onChange).toHaveBeenCalledWith(null)
  })
})
