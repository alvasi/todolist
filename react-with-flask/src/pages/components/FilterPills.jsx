import React from 'react'

export const PILL_DEFS = [
  { id: 'all', label: 'All' },
  { id: 'today', label: 'Today' },
  { id: 'upcoming', label: 'Upcoming' },
  { id: 'high', label: 'High' },
  { id: 'medium', label: 'Medium' },
  { id: 'low', label: 'Low' },
  { id: 'completed', label: 'Completed' },
]

function todayISO() {
  const d = new Date()
  const y = d.getFullYear()
  const m = String(d.getMonth() + 1).padStart(2, '0')
  const day = String(d.getDate()).padStart(2, '0')
  return `${y}-${m}-${day}`
}

function tomorrowISO() {
  const d = new Date()
  d.setDate(d.getDate() + 1)
  const y = d.getFullYear()
  const m = String(d.getMonth() + 1).padStart(2, '0')
  const day = String(d.getDate()).padStart(2, '0')
  return `${y}-${m}-${day}`
}

/** Map committed filters → which pill is active (best-effort). */
export function activePillFromFilters(filters) {
  if (filters.status === 'completed' && !filters.priority && !filters.due_date_from) {
    return 'completed'
  }
  if (filters.priority === 'high' && !filters.status && !filters.due_date_from) return 'high'
  if (filters.priority === 'medium' && !filters.status && !filters.due_date_from) return 'medium'
  if (filters.priority === 'low' && !filters.status && !filters.due_date_from) return 'low'
  const today = todayISO()
  if (
    filters.due_date_from === today &&
    filters.due_date_to === today &&
    !filters.status &&
    !filters.priority
  ) {
    return 'today'
  }
  if (
    filters.due_date_from === tomorrowISO() &&
    !filters.due_date_to &&
    !filters.status &&
    !filters.priority
  ) {
    return 'upcoming'
  }
  if (
    !filters.status &&
    !filters.priority &&
    !filters.due_date_from &&
    !filters.due_date_to
  ) {
    return 'all'
  }
  return null
}

/** Map pill id → filter object (replaces date/status/priority facets). */
export function filtersFromPill(pillId) {
  const base = {
    status: '',
    priority: '',
    team_id: '',
    due_date_from: '',
    due_date_to: '',
  }
  switch (pillId) {
    case 'today': {
      const t = todayISO()
      return { ...base, due_date_from: t, due_date_to: t }
    }
    case 'upcoming':
      return { ...base, due_date_from: tomorrowISO() }
    case 'high':
      return { ...base, priority: 'high' }
    case 'medium':
      return { ...base, priority: 'medium' }
    case 'low':
      return { ...base, priority: 'low' }
    case 'completed':
      return { ...base, status: 'completed' }
    case 'all':
    default:
      return base
  }
}

function FilterPills({ activePill, onSelect }) {
  return (
    <div className="filter-pills" role="toolbar" aria-label="Quick filters">
      {PILL_DEFS.map((pill) => (
        <button
          key={pill.id}
          type="button"
          className={`filter-pill${activePill === pill.id ? ' is-active' : ''}`}
          aria-pressed={activePill === pill.id}
          onClick={() => onSelect?.(pill.id)}
        >
          {pill.label}
        </button>
      ))}
    </div>
  )
}

export default FilterPills
