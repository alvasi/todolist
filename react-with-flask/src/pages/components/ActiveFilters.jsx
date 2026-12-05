import React from 'react'

function ActiveFilters({ filters, onClearFilters }) {
  const hasFilters =
    filters.status ||
    filters.priority ||
    filters.due_date_from ||
    filters.due_date_to

  if (!hasFilters) return null

  return (
    <div className="active-filters">
      <strong>Active filters:</strong>
      {filters.status && (
        <span className="filter-tag">Status: {filters.status.replace('_', ' ')}</span>
      )}
      {filters.priority && (
        <span className="filter-tag">Priority: {filters.priority}</span>
      )}
      {filters.due_date_from && (
        <span className="filter-tag">From: {filters.due_date_from}</span>
      )}
      {filters.due_date_to && (
        <span className="filter-tag">To: {filters.due_date_to}</span>
      )}
      <button type="button" onClick={onClearFilters} className="clear-filters">
        Clear all
      </button>
    </div>
  )
}

export default ActiveFilters
