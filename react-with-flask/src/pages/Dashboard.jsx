import React, { useEffect, useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import '../assets/Dashboard.css'
import DashboardHeader from '../pages/components/DashboardHeader'
import TaskCard from '../pages/components/TaskCard'
import AddTaskModal from '../pages/components/AddTaskModal'
import EditTaskModal from '../pages/components/EditTaskModal'
import FilterModal from '../pages/components/FilterModal'
import SortModal from '../pages/components/SortModal'
import ActiveSort from '../pages/components/ActiveSort'
import Banner from '../pages/components/Banner'
import Modal from '../pages/components/Modal'
import BottomNav from '../pages/components/BottomNav'
import FilterPills, {
  activePillFromFilters,
  filtersFromPill,
} from '../pages/components/FilterPills'
import { useAuth } from '../auth/AuthProvider'
import { useTasks } from '../hooks/useTasks'
import { apiJson } from '../api/client'

const emptyFilters = {
  status: '',
  priority: '',
  team_id: '',
  due_date_from: '',
  due_date_to: '',
}

function filtersFromSearch(searchParams) {
  return {
    ...emptyFilters,
    status: searchParams.get('status') || '',
    priority: searchParams.get('priority') || '',
    due_date_from: searchParams.get('due_date_from') || '',
    due_date_to: searchParams.get('due_date_to') || '',
  }
}

function sortFromSearch(searchParams) {
  return {
    sort_by: searchParams.get('sort_by') || 'created_at',
    sort_order: searchParams.get('sort_order') || 'desc',
  }
}

function writeSearchParams(setSearchParams, filters, sort) {
  const next = new URLSearchParams()
  if (filters.status) next.set('status', filters.status)
  if (filters.priority) next.set('priority', filters.priority)
  if (filters.due_date_from) next.set('due_date_from', filters.due_date_from)
  if (filters.due_date_to) next.set('due_date_to', filters.due_date_to)
  const defaultSort = sort.sort_by === 'created_at' && sort.sort_order === 'desc'
  if (!defaultSort) {
    if (sort.sort_by) next.set('sort_by', sort.sort_by)
    if (sort.sort_order) next.set('sort_order', sort.sort_order)
  }
  setSearchParams(next, { replace: true })
}

function Dashboard() {
  const { user, logout } = useAuth()
  const { tasks, loading, error, fetchTasks, nextOffset } = useTasks()
  const pageSize = 20
  const [searchParams, setSearchParams] = useSearchParams()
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

  const [filters, setFilters] = useState(() => filtersFromSearch(searchParams))
  const [draftFilters, setDraftFilters] = useState(() => filtersFromSearch(searchParams))
  const [sort, setSort] = useState(() => sortFromSearch(searchParams))
  const [draftSort, setDraftSort] = useState(() => sortFromSearch(searchParams))

  const navigate = useNavigate()

  const hasActiveFilters = Boolean(
    filters.status ||
      filters.priority ||
      filters.due_date_from ||
      filters.due_date_to
  )

  const showMessage = (message, type = 'info') => {
    setBanner({ message, type })
  }

  const handleUnauthorized = async () => {
    await logout()
    navigate('/login')
  }

  const reloadTasks = async () => {
    try {
      await fetchTasks(filters, sort, { append: false, offset: 0, limit: pageSize })
    } catch (err) {
      if (String(err.message || '').includes('Authentication')) {
        await handleUnauthorized()
      }
    }
  }

  const loadMore = async () => {
    if (nextOffset == null) return
    try {
      await fetchTasks(filters, sort, {
        append: true,
        offset: nextOffset,
        limit: pageSize,
      })
    } catch (err) {
      if (String(err.message || '').includes('Authentication')) {
        await handleUnauthorized()
      }
    }
  }

  useEffect(() => {
    if (!user) return
    reloadTasks()
  }, [user, filters, sort])

  const commitFilters = (nextFilters) => {
    setFilters(nextFilters)
    writeSearchParams(setSearchParams, nextFilters, sort)
  }

  const commitSort = (nextSort) => {
    setSort(nextSort)
    writeSearchParams(setSearchParams, filters, nextSort)
  }

  const handleAddTask = async (e) => {
    e.preventDefault()
    try {
      const { response, data } = await apiJson('/api/todos', {
        method: 'POST',
        body: JSON.stringify(newTask),
      })
      if (response.status === 401) {
        await handleUnauthorized()
        return
      }
      if (!response.ok) {
        showMessage(data?.message || 'Failed to create task', 'error')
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
      reloadTasks()
    } catch (err) {
      console.error('Error creating task:', err)
      showMessage('Failed to create task. Please try again.', 'error')
    }
  }

  const handleEditTask = async (e) => {
    e.preventDefault()
    try {
      const { response, data } = await apiJson(`/api/todos/${editingTask.id}`, {
        method: 'PATCH',
        body: JSON.stringify(editFormData),
      })
      if (response.status === 401) {
        await handleUnauthorized()
        return
      }
      if (!response.ok) {
        showMessage(data?.message || 'Failed to update task', 'error')
        return
      }
      setShowEditModal(false)
      setEditingTask(null)
      showMessage('Task updated', 'success')
      reloadTasks()
    } catch (err) {
      console.error('Error updating task:', err)
      showMessage('Failed to update task. Please try again.', 'error')
    }
  }

  const confirmDeleteTask = async () => {
    if (!showDeleteConfirm) return
    const { id } = showDeleteConfirm
    try {
      const { response, data } = await apiJson(`/api/todos/${id}`, {
        method: 'DELETE',
      })
      if (response.status === 401) {
        await handleUnauthorized()
        return
      }
      if (!response.ok) {
        showMessage(data?.message || 'Failed to delete task', 'error')
        return
      }
      showMessage('Task deleted', 'success')
      reloadTasks()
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
    await logout()
    navigate('/login')
  }

  const clearFilters = () => {
    const cleared = { ...emptyFilters }
    setDraftFilters(cleared)
    commitFilters(cleared)
  }

  const openFilterModal = () => {
    setDraftFilters({ ...filters })
    setShowFilterModal(true)
  }

  const openSortModal = () => {
    setDraftSort({ ...sort })
    setShowSortModal(true)
  }

  const activePill = activePillFromFilters(filters)
  const navActive =
    activePill === 'today'
      ? 'today'
      : activePill === 'upcoming'
        ? 'upcoming'
        : showFilterModal
          ? 'filters'
          : 'tasks'

  const applyPill = (pillId) => {
    const next = filtersFromPill(pillId)
    setDraftFilters(next)
    commitFilters(next)
  }

  const onBottomNav = (id) => {
    if (id === 'filters') {
      openFilterModal()
      return
    }
    if (id === 'today') {
      applyPill('today')
      return
    }
    if (id === 'upcoming') {
      applyPill('upcoming')
      return
    }
    applyPill('all')
  }

  if (!user) {
    return <div className="dashboard-loading">Loading...</div>
  }

  return (
    <div className="dashboard-shell">
      <div className="dashboard-container">
        <DashboardHeader user={user} onLogout={handleLogout} onMenu={openSortModal} />

        <Banner
          message={banner?.message}
          type={banner?.type}
          onDismiss={() => setBanner(null)}
        />

        <button
          type="button"
          className="btn-add-hero"
          onClick={() => setShowAddModal(true)}
        >
          + Add task
        </button>

        <div className="tasks-heading-row">
          <h1 className="tasks-heading">My Tasks</h1>
          <button type="button" className="linkish" onClick={reloadTasks}>
            Refresh
          </button>
        </div>

        <FilterPills activePill={activePill || 'all'} onSelect={applyPill} />

        <ActiveSort
          sort={sort}
          onClearSort={() =>
            commitSort({ sort_by: 'created_at', sort_order: 'desc' })
          }
        />

        <div className="tasks-container">
          {loading ? (
            <div className="loading">Loading tasks...</div>
          ) : error ? (
            <div className="error">
              {error}{' '}
              <button type="button" onClick={reloadTasks}>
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
            <>
              <div className="tasks-list">
                {tasks.map((task) => (
                  <TaskCard
                    key={task.id}
                    task={task}
                    onEdit={openEditModal}
                    onDelete={(id, title) => setShowDeleteConfirm({ id, title })}
                  />
                ))}
              </div>
              {nextOffset != null ? (
                <div className="load-more-row">
                  <button type="button" onClick={loadMore} disabled={loading}>
                    {loading ? 'Loading…' : 'Load more'}
                  </button>
                </div>
              ) : null}
            </>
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
          setFilters={commitFilters}
          draftFilters={draftFilters}
          setDraftFilters={setDraftFilters}
        />

        <SortModal
          show={showSortModal}
          onClose={() => setShowSortModal(false)}
          sort={draftSort}
          setSort={setDraftSort}
          onApply={() => {
            commitSort({ ...draftSort })
            setShowSortModal(false)
          }}
        />

        <Modal
          show={Boolean(showDeleteConfirm)}
          onClose={() => setShowDeleteConfirm(null)}
          title="Delete this task?"
        >
          {showDeleteConfirm ? (
            <>
              <p>Remove “{showDeleteConfirm.title}”?</p>
              <div className="modal-buttons">
                <button type="button" onClick={() => setShowDeleteConfirm(null)}>
                  Cancel
                </button>
                <button type="button" onClick={confirmDeleteTask}>
                  Delete
                </button>
              </div>
            </>
          ) : null}
        </Modal>
      </div>

      <BottomNav active={navActive} onSelect={onBottomNav} />
    </div>
  )
}

export default Dashboard
