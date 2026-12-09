import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import { Link, NavLink, useNavigate } from 'react-router'
import { hasRole, useAuth } from '../auth/AuthContext'
import Avatar from './Avatar'
import NavDropdown from './NavDropdown'
import LanguageSwitcher from './LanguageSwitcher'

function DropdownItem({ to, label, onClick }: { to: string; label: string; onClick: () => void }) {
  return (
    <li>
      <NavLink to={to} end className="dropdown-item" onClick={onClick}>
        {label}
      </NavLink>
    </li>
  )
}

function Item({ to, label, onClick }: { to: string; label: string; onClick: () => void }) {
  return (
    <li className="nav-item">
      <NavLink to={to} end className="nav-link" onClick={onClick}>
        {label}
      </NavLink>
    </li>
  )
}

export default function NavBar() {
  const { t } = useTranslation()
  const { user, logout } = useAuth()
  const navigate = useNavigate()
  const [open, setOpen] = useState(false)
  const close = () => setOpen(false)

  const handleLogout = async () => {
    close()
    await logout()
    navigate('/')
  }

  return (
    <nav className="navbar navbar-expand-lg navbar-dark bg-dark">
      <div className="container">
        <Link className="navbar-brand" to="/" onClick={close}>
          {t('app.name')}
        </Link>
        <button
          className="navbar-toggler"
          type="button"
          aria-controls="main-nav"
          aria-expanded={open}
          aria-label="Menu"
          onClick={() => setOpen(!open)}
        >
          <span className="navbar-toggler-icon" />
        </button>
        <div className={`collapse navbar-collapse ${open ? 'show' : ''}`} id="main-nav">
          <ul className="navbar-nav me-auto">
            <Item to="/" label={t('nav.home')} onClick={close} />
            <Item to="/submit" label={t('nav.submitVideo')} onClick={close} />
            {hasRole(user, 'moderator') && (
              <NavDropdown label={t('nav.management')}>
                <DropdownItem to="/pending" label={t('nav.pending')} onClick={close} />
                <DropdownItem to="/declined" label={t('nav.declined')} onClick={close} />
                <li><hr className="dropdown-divider" /></li>
                <DropdownItem to="/tournaments" label={t('nav.tournaments')} onClick={close} />
                <DropdownItem to="/teams" label={t('nav.teams')} onClick={close} />
                <DropdownItem to="/channels" label={t('nav.channels')} onClick={close} />
              </NavDropdown>
            )}
            {hasRole(user, 'admin') && (
              <NavDropdown label={t('nav.administration')}>
                <DropdownItem to="/admin/users" label={t('nav.users')} onClick={close} />
                <DropdownItem to="/admin/deleted" label={t('nav.deleted')} onClick={close} />
              </NavDropdown>
            )}
          </ul>
          <div className="d-flex align-items-center gap-3">
            <LanguageSwitcher />
            {user ? (
              <>
                <button type="button" className="btn btn-sm btn-outline-light" onClick={handleLogout}>
                  {t('nav.logout')}
                </button>
                <Link to="/account" title={t('nav.account')} aria-label={t('nav.account')} onClick={close}>
                  <Avatar user={user} />
                </Link>
              </>
            ) : (
              <>
                <Link className="btn btn-sm btn-outline-light" to="/login" onClick={close}>
                  {t('nav.login')}
                </Link>
                <Link className="btn btn-sm btn-light" to="/register" onClick={close}>
                  {t('nav.register')}
                </Link>
              </>
            )}
          </div>
        </div>
      </div>
    </nav>
  )
}
