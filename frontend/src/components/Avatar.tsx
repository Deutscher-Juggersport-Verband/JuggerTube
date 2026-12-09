import { useTranslation } from 'react-i18next'
import type { User } from '../api/auth'

/** Profilbild bzw. Platzhalter (leeres div mit Hintergrundfarbe), user-accounts.md */
export default function Avatar({ user, size = 32 }: { user: User; size?: number }) {
  const { t } = useTranslation()
  const style = { width: size, height: size }
  if (user.picture_url) {
    return (
      <img
        src={user.picture_url}
        alt={t('nav.profilePicture')}
        className="avatar rounded-circle"
        style={style}
        data-testid="avatar-image"
      />
    )
  }
  return <div className="avatar avatar-placeholder rounded-circle" style={style} data-testid="avatar-placeholder" />
}
