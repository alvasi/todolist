import React from 'react'

function Banner({ message, type = 'info', onDismiss }) {
  if (!message) return null
  return (
    <div className={`app-banner app-banner-${type}`} role="status">
      <span>{message}</span>
      {onDismiss && (
        <button type="button" className="app-banner-dismiss" onClick={onDismiss}>
          Dismiss
        </button>
      )}
    </div>
  )
}

export default Banner
