import { useState } from 'react'
import { useTranslation } from 'react-i18next'
import type { Video } from '../api/types'
import { SuccessAlert } from '../components/forms'
import VideoForm from '../components/VideoForm'

/** Video einreichen: Gast/USER -> PENDING, MODERATOR/ADMIN -> APPROVED (Backend entscheidet) */
export default function SubmitVideoPage() {
  const { t } = useTranslation()
  const [saved, setSaved] = useState<Video | null>(null)
  const [formKey, setFormKey] = useState(0)

  return (
    <div className="row justify-content-center">
      <div className="col-lg-8 form-card">
        <h1>{t('pages.submitVideo')}</h1>
        {saved && (
          <SuccessAlert>
            {t(saved.status === 'approved' ? 'videoForm.savedApproved' : 'videoForm.savedPending', { name: saved.name })}
          </SuccessAlert>
        )}
        <VideoForm key={formKey} onSaved={(video) => {
          setSaved(video)
          setFormKey((k) => k + 1)
          window.scrollTo(0, 0)
        }} />
      </div>
    </div>
  )
}
