import React, { useEffect, useId, useRef } from 'react'

function getFocusable(container) {
  if (!container) return []
  return Array.from(
    container.querySelectorAll(
      'a[href], button:not([disabled]), textarea:not([disabled]), input:not([disabled]), select:not([disabled]), [tabindex]:not([tabindex="-1"])'
    )
  ).filter((el) => !el.hasAttribute('disabled') && el.tabIndex !== -1)
}

/**
 * Shared modal: overlay click, Escape, focus trap, restore focus, dialog semantics.
 */
function Modal({ show, onClose, title, children, labelledBy }) {
  const dialogRef = useRef(null)
  const previousFocus = useRef(null)
  const titleId = useId()
  const labelId = labelledBy || titleId

  useEffect(() => {
    if (!show) return undefined
    previousFocus.current = document.activeElement
    const node = dialogRef.current
    const focusables = getFocusable(node)
    ;(focusables[0] || node)?.focus()

    const onKeyDown = (e) => {
      if (e.key === 'Escape') {
        e.preventDefault()
        onClose?.()
        return
      }
      if (e.key !== 'Tab' || !node) return
      const items = getFocusable(node)
      if (items.length === 0) {
        e.preventDefault()
        return
      }
      const first = items[0]
      const last = items[items.length - 1]
      if (e.shiftKey && document.activeElement === first) {
        e.preventDefault()
        last.focus()
      } else if (!e.shiftKey && document.activeElement === last) {
        e.preventDefault()
        first.focus()
      }
    }

    document.addEventListener('keydown', onKeyDown)
    return () => {
      document.removeEventListener('keydown', onKeyDown)
      if (previousFocus.current && typeof previousFocus.current.focus === 'function') {
        previousFocus.current.focus()
      }
    }
  }, [show, onClose])

  if (!show) return null

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div
        ref={dialogRef}
        className="modal-content"
        role="dialog"
        aria-modal="true"
        aria-labelledby={title ? labelId : labelledBy}
        tabIndex={-1}
        onClick={(e) => e.stopPropagation()}
      >
        {title ? <h2 id={labelId}>{title}</h2> : null}
        {children}
      </div>
    </div>
  )
}

export default Modal
