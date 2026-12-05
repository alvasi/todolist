import { useCallback, useState } from 'react'
import { apiJson } from '../api/client'

export function useTasks() {
  const [tasks, setTasks] = useState([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  const fetchTasks = useCallback(async (filters = {}, sort = {}) => {
    setLoading(true)
    setError(null)
    try {
      const params = new URLSearchParams()
      if (filters.status) params.append('status', filters.status)
      if (filters.priority) params.append('priority', filters.priority)
      if (filters.due_date_from) params.append('due_date_from', filters.due_date_from)
      if (filters.due_date_to) params.append('due_date_to', filters.due_date_to)
      params.append('sort_by', sort.sort_by || 'created_at')
      params.append('sort_order', sort.sort_order || 'desc')
      if (filters.limit != null) params.append('limit', String(filters.limit))
      if (filters.offset != null) params.append('offset', String(filters.offset))

      const qs = params.toString()
      const { response, data } = await apiJson(qs ? `/api/todos?${qs}` : '/api/todos')
      if (response.status === 401) {
        throw new Error(data?.message || 'Authentication required')
      }
      if (!response.ok) {
        throw new Error(data?.message || 'Failed to fetch tasks')
      }
      setTasks(data.tasks || [])
      return data
    } catch (err) {
      setError(err.message || 'Failed to load tasks')
      throw err
    } finally {
      setLoading(false)
    }
  }, [])

  return { tasks, setTasks, loading, error, fetchTasks }
}
