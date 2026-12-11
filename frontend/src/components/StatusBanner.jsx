export default function StatusBanner({
  message,
  onDismiss,
  variant = 'info',
}) {
  if (!message) {
    return null
  }

  const role = variant === 'error' ? 'alert' : 'status'

  return (
    <div className={`status-banner status-banner-${variant}`} role={role}>
      <span>{message}</span>
      {onDismiss && (
        <button
          aria-label="Dismiss message"
          className="status-banner-dismiss"
          onClick={onDismiss}
          type="button"
        >
          Dismiss
        </button>
      )}
    </div>
  )
}
