import React from 'react'

/** Two slanted bars — Phase 0 Listline-mobile mark */
function BrandMark({ className = '' }) {
  return (
    <span className={`brand-mark ${className}`.trim()} aria-hidden="true">
      <span className="brand-mark-bar brand-mark-bar--dark" />
      <span className="brand-mark-bar brand-mark-bar--lime" />
    </span>
  )
}

export default BrandMark
