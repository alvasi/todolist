import React from 'react'

function AddTaskModal({ show, onClose, onSubmit, newTask, setNewTask }) {
  if (!show) return null

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div
        className="modal-content"
        onClick={(e) => e.stopPropagation()}
        role="dialog"
        aria-modal="true"
        aria-labelledby="add-task-title"
      >
        <h2 id="add-task-title">Create task</h2>
        <form onSubmit={onSubmit}>
          <div className="form-group">
            <label htmlFor="title-input">Title</label>
            <input
              id="title-input"
              type="text"
              value={newTask.title}
              onChange={(e) => setNewTask({ ...newTask, title: e.target.value })}
              required
            />
          </div>

          <div className="form-group">
            <label htmlFor="description-input">Description</label>
            <textarea
              id="description-input"
              value={newTask.task_description}
              onChange={(e) =>
                setNewTask({ ...newTask, task_description: e.target.value })
              }
              rows="3"
            />
          </div>

          <div className="form-group">
            <label htmlFor="due-date-input">Due date</label>
            <input
              id="due-date-input"
              type="date"
              value={newTask.due_date}
              onChange={(e) => setNewTask({ ...newTask, due_date: e.target.value })}
            />
          </div>

          <div className="form-group">
            <label htmlFor="status-select">Status</label>
            <select
              id="status-select"
              value={newTask.task_status}
              onChange={(e) => setNewTask({ ...newTask, task_status: e.target.value })}
            >
              <option value="not_started">Not started</option>
              <option value="in_progress">In progress</option>
              <option value="completed">Completed</option>
              <option value="archived">Archived</option>
            </select>
          </div>

          <div className="form-group">
            <label htmlFor="priority-select">Priority</label>
            <select
              id="priority-select"
              value={newTask.task_priority}
              onChange={(e) =>
                setNewTask({ ...newTask, task_priority: e.target.value })
              }
            >
              <option value="low">Low</option>
              <option value="medium">Medium</option>
              <option value="high">High</option>
              <option value="urgent">Urgent</option>
            </select>
          </div>

          <div className="modal-buttons">
            <button type="button" onClick={onClose}>
              Cancel
            </button>
            <button type="submit">Create task</button>
          </div>
        </form>
      </div>
    </div>
  )
}

export default AddTaskModal
