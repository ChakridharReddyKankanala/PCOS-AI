import { useState } from 'react'
import { downloadReport } from '../lib/api'

function saveBlob(blob, name) {
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = name
  document.body.appendChild(a)
  a.click()
  a.remove()
  setTimeout(() => URL.revokeObjectURL(url), 2000)
}

export default function ReportDownload({ reportId, className = '' }) {
  const [step, setStep] = useState('idle') // idle | downloading | done
  const [error, setError] = useState('')

  const download = async () => {
    setError('')
    setStep('downloading')
    try {
      const blob = await downloadReport(reportId)
      saveBlob(blob, `PCOS-XAI-${reportId}.pdf`)
      setStep('done')
    } catch (e) {
      setError(e.message)
      setStep('idle')
    }
  }

  const link = 'font-semibold text-teal-deep underline underline-offset-4 hover:text-ink'

  return (
    <div className={className}>
      <div className="flex flex-wrap items-center gap-x-4 gap-y-1">
        <button type="button" onClick={download} disabled={step === 'downloading'} className={`${link} disabled:opacity-60`}>
          {step === 'downloading' ? 'Downloading' : step === 'done' ? 'Download again' : 'Download PDF'}
        </button>
        {step === 'done' && <span className="text-sm text-ink-3">Saved to your downloads.</span>}
      </div>

      {error && (
        <p role="alert" className="mt-1 text-sm font-semibold text-berry">
          {error}
        </p>
      )}
    </div>
  )
}
