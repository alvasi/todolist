import React, { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import '../assets/Dashboard.css'
import DashboardHeader from '../pages/components/DashboardHeader'
import TaskCard from '../pages/components/TaskCard'
import AddTaskModal from '../pages/components/AddTaskModal'
import EditTaskModal from '../pages/components/EditTaskModal'
import FilterModal from '../pages/components/FilterModal'
import SortModal from '../pages/components/SortModal'
import ActiveFilters from '../pages/components/ActiveFilters'
import ActiveSort from '../pages/components/ActiveSort'
import Banner from '../pages/components/Banner'

const emptyFilters = {
  status: '',
  priority: '',
  team_id: '',
  due_date_from: '',
  due_date_to: '',
}

function Dashboard() {
  const [user, setUser] = useState(null)
  const [tasks, setTasks] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)
  const [banner, setBanner] = useState(null)

  const [showAddModal, setShowAddModal] = useState(false)
  const [showFilterModal, setShowFilterModal] = useState(false)
  const [showSortModal, setShowSortModal] = useState(false)
  const [showEditModal, setShowEditModal] = useState(false)
  const [showDeleteConfirm, setShowDeleteConfirm] = useState(null)
  const [editingTask, setEditingTask] = useState(null)
  const [editFormData, setEditFormData] = useState({
    title: '',
    task_description: '',
    due_date: '',
    task_status: '',
    task_priority: '',
  })

  const [newTask, setNewTask] = useState({
    title: '',
    task_description: '',
    due_date: '',
    task_status: 'not_started',
    task_priority: 'medium',
  })

  const [filters, setFilters] = useState({ ...emptyFilters })
  const [draftFilters, setDraftFilters] = useState({ ...emptyFilters })

  const [sort, setSort] = useState({
    sort_by: 'created_at',
    sort_order: 'desc',
  })
  const [draftSort, setDraftSort] = useState({
    sort_by: 'created_at',
    sort_order: 'desc',
  })

  const navigate = useNavigate()

  const hasActiveFilters = Boolean(
    filters.status ||
      filters.priority ||
      filters.due_date_from ||
      filters.due_date_to
  )

  useEffect(() => {
    const userData = localStorage.getItem('user')
    if (!userData) {
      navigate('/login')
      return
    }
    setUser(JSON.parse(userData))
    fetchTasks()
  }, [filters, sort])

  const showMessage = (message, type = 'info') => {
    setBanner({ message, type })
  }

  const fetchTasks = async () => {
    setLoading(true)
    setError(null)

    try {
      const params = new URLSearchParams()
      if (filters.status) params.append('status', filters.status)
      if (filters.priority) params.append('priority', filters.priority)
      if (filters.due_date_from) params.append('due_date_from', filters.due_date_from)
      if (filters.due_date_to) params.append('due_date_to', filters.due_date_to)
      params.append('sort_by', sort.sort_by)
      params.append('sort_order', sort.sort_order)

      const queryString = params.toString()
      const url = queryString ? `/api/todos?${queryString}` : '/api/todos'

      const response = await fetch(url, {
        method: 'GET',
        credentials: 'include',
        headers: { 'Content-Type': 'application/json' },
      })

      if (response.status === 401) {
        localStorage.removeItem('user')
        navigate('/login')
        return
      }

      if (!response.ok) {
        throw new Error('Failed to fetch tasks')
      }

      const data = await response.json()
      setTasks(data.tasks || [])
    } catch (err) {
      console.error('Error fetching tasks:', err)
      setError('Failed to load tasks. Please try again.')
    } finally {
      setLoading(false)
    }
  }

  const handleAddTask = async (e) => {
    e.preventDefault()
    try {
      const response = await fetch('/api/todos', {
        method: 'POST',
        credentials: 'include',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(newTask),
      })

      if (response.status === 401) {
        localStorage.removeItem('user')
        navigate('/login')
        return
      }

      if (!response.ok) {
        const data = await response.json().catch(() => ({}))
        showMessage(data.message || 'Failed to create task', 'error')
        return
      }

      setNewTask({
        title: '',
        task_description: '',
        due_date: '',
        task_status: 'not_started',
        task_priority: 'medium',
      })
      setShowAddModal(false)
      showMessage('Task created', 'success')
      fetchTasks()
    } catch (err) {
      console.error('Error creating task:', err)
      showMessage('Failed to create task. Please try again.', 'error')
    }
  }

  const handleEditTask = async (e) => {
    e.preventDefault()
    try {
      const response = await fetch(`/api/todos/${editingTask.id}`, {
        method: 'PATCH',
        credentials: 'include',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(editFormData),
      })

      const data = await response.json().catch(() => ({}))

      if (response.status === 401) {
        localStorage.removeItem('user')
        navigate('/login')
        return
      }

      if (!response.ok) {
        showMessage(data.message || 'Failed to update task', 'error')
        return
      }

      setShowEditModal(false)
      setEditingTask(null)
      showMessage('Task updated', 'success')
      fetchTasks()
    } catch (err) {
      console.error('Error updating task:', err)
      showMessage('Failed to update task. Please try again.', 'error')
    }
  }

  const confirmDeleteTask = async () => {
    if (!showDeleteConfirm) return
    const { id } = showDeleteConfirm
    try {
      const response = await fetch(`/api/todos/${id}`, {
        method: 'DELETE',
        credentials: 'include',
        headers: { 'Content-Type': 'application/json' },
      })
      const data = await response.json().catch(() => ({}))
      if (response.status === 401) {
        localStorage.removeItem('user')
        navigate('/login')
        return
      }
      if (!response.ok) {
        showMessage(data.message || 'Failed to delete task', 'error')
        return
      }
      showMessage('Task deleted', 'success')
      fetchTasks()
    } catch (err) {
      console.error('Error deleting task:', err)
      showMessage('Failed to delete task. Please try again.', 'error')
    } finally {
      setShowDeleteConfirm(null)
    }
  }

  const openEditModal = (task) => {
    if (task.permission !== 'edit' && task.permission !== 'owner') {
      showMessage('You do not have permission to edit this task', 'error')
      return
    }
    setEditingTask(task)
    setEditFormData({
      title: task.title,
      task_description: task.description || '',
      due_date: task.due_date || '',
      task_status: task.task_status,
      task_priority: task.task_priority,
    })
    setShowEditModal(true)
  }

  const handleLogout = async () => {
    try {
      await fetch('/api/logout', {
        method: 'POST',
        credentials: 'include',
        headers: { 'Content-Type': 'application/json' },
      })
    } catch (err) {
      console.error('Logout error:', err)
    } finally {
      localStorage.removeItem('user')
      navigate('/login')
    }
  }

  const clearFilters = () => {
    setFilters({ ...emptyFilters })
    setDraftFilters({ ...emptyFilters })
  }

  const openFilterModal = () => {
    setDraftFilters({ ...filters })
    setShowFilterModal(true)
  }

  const openSortModal = () => {
    setDraftSort({ ...sort })
    setShowSortModal(true)
  }

  if (!user) {
    return <div>Loading...</div>
  }

  return (
    <div className="dashboard-container">
      <DashboardHeader
        user={user}
        onAddTask={() => setShowAddModal(true)}
        onFilter={openFilterModal}
        onSort={openSortModal}
        onLogout={handleLogout}
        onRefresh={fetchTasks}
      />

      <Banner
        message={banner?.message}
        type={banner?.type}
        onDismiss={() => setBanner(null)}
      />

      <ActiveFilters filters={filters} onClearFilters={clearFilters} />
      <ActiveSort
        sort={sort}
        onClearSort={() =>
          setSort({ sort_by: 'created_at', sort_order: 'desc' })
        }
      />

      <div className="tasks-container">
        {loading ? (
          <div className="loading">Loading tasks...</div>
        ) : error ? (
          <div className="error">
            {error}{' '}
            <button type="button" onClick={fetchTasks}>
              Retry
            </button>
          </div>
        ) : tasks.length === 0 ? (
          <div className="no-tasks">
            {hasActiveFilters ? (
              <>
                <p>No tasks match these filters.</p>
                <button type="button" onClick={clearFilters}>
                  Clear filters
                </button>
              </>
            ) : (
              <>
                <p>Nothing here yet. Create your first task.</p>
                <button type="button" onClick={() => setShowAddModal(true)}>
                  Create task
                </button>
              </>
            )}
          </div>
        ) : (
          <div className="tasks-grid">
            {tasks.map((task) => (
              <TaskCard
                key={task.id}
                task={task}
                onEdit={openEditModal}
                onDelete={(id, title) => setShowDeleteConfirm({ id, title })}
              />
            ))}
          </div>
        )}
      </div>

      <AddTaskModal
        show={showAddModal}
        onClose={() => setShowAddModal(false)}
        onSubmit={handleAddTask}
        newTask={newTask}
        setNewTask={setNewTask}
      />

      <EditTaskModal
        show={showEditModal}
        onClose={() => setShowEditModal(false)}
        onSubmit={handleEditTask}
        editFormData={editFormData}
        setEditFormData={setEditFormData}
      />

      <FilterModal
        show={showFilterModal}
        onClose={() => setShowFilterModal(false)}
        filters={filters}
        setFilters={setFilters}
        draftFilters={draftFilters}
        setDraftFilters={setDraftFilters}
      />

      <SortModal
        show={showSortModal}
        onClose={() => {
          setSort({ ...draftSort })
          setShowSortModal(false)
        }}
        sort={draftSort}
        setSort={setDraftSort}
      />

      {showDeleteConfirm && (
        <div className="modal-overlay" onClick={() => setShowDeleteConfirm(null)}>
          <div
            className="modal-content"
            role="dialog"
            aria-modal="true"
            onClick={(e) => e.stopPropagation()}
          >
            <h2>Delete this task?</h2>
            <p>Remove “{showDeleteConfirm.title}”?</p>
            <div className="modal-buttons">
              <button type="button" onClick={() => setShowDeleteConfirm(null)}>
                Cancel
              </button>
              <button type="button" onClick={confirmDeleteTask}>
                Delete
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

export default Dashboard
