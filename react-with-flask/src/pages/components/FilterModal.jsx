import React from 'react'

function FilterModal({ show, onClose, filters, setFilters, draftFilters, setDraftFilters }) {
  if (!show) return null

  const draft = draftFilters || filters
  const setDraft = setDraftFilters || setFilters

  const apply = () => {
    if (setFilters && draftFilters) {
      setFilters({ ...draftFilters })
    }
    onClose()
  }

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div
        className="modal-content"
        onClick={(e) => e.stopPropagation()}
        role="dialog"
        aria-modal="true"
        aria-labelledby="filter-title"
      >
        <h2 id="filter-title">Filter tasks</h2>
        <div className="form-group">
          <label htmlFor="filter-status">Status</label>
          <select
            id="filter-status"
            value={draft.status}
            onChange={(e) => setDraft({ ...draft, status: e.target.value })}
          >
            <option value="">All</option>
            <option value="not_started">Not started</option>
            <option value="in_progress">In progress</option>
            <option value="completed">Completed</option>
            <option value="archived">Archived</option>
          </select>
        </div>

        <div className="form-group">
          <label htmlFor="filter-priority">Priority</label>
          <select
            id="filter-priority"
            value={draft.priority}
            onChange={(e) => setDraft({ ...draft, priority: e.target.value })}
          >
            <option value="">All</option>
            <option value="low">Low</option>
            <option value="medium">Medium</option>
            <option value="high">High</option>
            <option value="urgent">Urgent</option>
          </select>
        </div>

        <div className="form-group">
          <label htmlFor="filter-due-from">Due date from</label>
          <input
            id="filter-due-from"
            type="date"
            value={draft.due_date_from}
            onChange={(e) => setDraft({ ...draft, due_date_from: e.target.value })}
          />
        </div>

        <div className="form-group">
          <label htmlFor="filter-due-to">Due date to</label>
          <input
            id="filter-due-to"
            type="date"
            value={draft.due_date_to}
            onChange={(e) => setDraft({ ...draft, due_date_to: e.target.value })}
          />
        </div>

        <div className="modal-buttons">
          <button
            type="button"
            onClick={() =>
              setDraft({
                status: '',
                priority: '',
                team_id: '',
                due_date_from: '',
                due_date_to: '',
              })
            }
          >
            Clear all
          </button>
          <button type="button" onClick={apply}>
            Apply
          </button>
        </div>
      </div>
    </div>
  )
}

export default FilterModal
