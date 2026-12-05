import React from 'react'

function formatDue(due) {
  if (!due) return null
  try {
    const d = new Date(`${due}T00:00:00`)
    return d.toLocaleDateString(undefined, { month: 'short', day: 'numeric' })
  } catch {
    return due
  }
}

function TaskCard({ task, onEdit, onDelete }) {
  const canEdit = task.permission === 'edit' || task.permission === 'owner'
  const dueLabel = formatDue(task.due_date)
  const priority = task.task_priority || 'medium'

  return (
    <article className="task-card">
      <div className="task-card-row">
        <button
          type="button"
          className="task-card-open"
          onClick={() => onEdit && onEdit(task)}
          disabled={!canEdit}
        >
          <h3 className="task-title">{task.title}</h3>
          <p className="task-meta">
            <span className={`task-meta-priority priority-${priority}`}>{priority}</span>
            {dueLabel ? <span className="task-meta-due">Due {dueLabel}</span> : null}
            {task.task_status && task.task_status !== 'not_started' ? (
              <span className="task-meta-status">
                {String(task.task_status).replace(/_/g, ' ')}
              </span>
            ) : null}
          </p>
        </button>
        {task.permission === 'owner' && (
          <button
            type="button"
            onClick={() => onDelete(task.id, task.title)}
            className="btn-delete-icon"
            aria-label={`Delete task ${task.title}`}
          >
            Delete
          </button>
        )}
      </div>
    </article>
  )
}

export default TaskCard
