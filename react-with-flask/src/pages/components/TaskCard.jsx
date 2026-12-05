import React from 'react'

function TaskCard({ task, onEdit, onDelete }) {
  const canEdit = task.permission === 'edit' || task.permission === 'owner'
  const statusLabel = (task.task_status || '').replace(/_/g, ' ')

  return (
    <div className="task-card">
      <div className="task-card-main">
        <button
          type="button"
          className="task-card-open"
          onClick={() => onEdit && onEdit(task)}
          disabled={!canEdit}
        >
          <h3 className="task-title">{task.title}</h3>
          <p className="task-description">{task.description || 'No description'}</p>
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
      <div className="task-card-meta-row">
        <span className={`status-badge status-${task.task_status}`}>{statusLabel}</span>
        <span className={`priority-badge priority-${task.task_priority}`}>
          {task.task_priority}
        </span>
        <span className="metadata-value">
          {task.due_date ? `Due ${task.due_date}` : 'No due date'}
        </span>
      </div>
    </div>
  )
}

export default TaskCard
