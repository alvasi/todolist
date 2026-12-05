import React from 'react'

const items = [
  { id: 'tasks', label: 'Tasks' },
  { id: 'today', label: 'Today' },
  { id: 'upcoming', label: 'Upcoming' },
  { id: 'filters', label: 'Filters' },
]

function BottomNav({ active = 'tasks', onSelect }) {
  return (
    <nav className="bottom-nav" aria-label="Primary">
      {items.map((item) => (
        <button
          key={item.id}
          type="button"
          className={`bottom-nav-item${active === item.id ? ' is-active' : ''}`}
          onClick={() => onSelect?.(item.id)}
        >
          {item.label}
        </button>
      ))}
    </nav>
  )
}

export default BottomNav
