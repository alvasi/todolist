import { useCallback, useState } from 'react'
import { apiJson } from '../api/client'

export function useTeams() {
  const [teams, setTeams] = useState([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  const fetchTeams = useCallback(async () => {
    setLoading(true)
    setError(null)
    try {
      const { response, data } = await apiJson('/api/teams')
      if (!response.ok) {
        throw new Error(data?.message || 'Failed to fetch teams')
      }
      setTeams(data.teams || [])
      return data.teams || []
    } catch (err) {
      setError(err.message || 'Failed to load teams')
      throw err
    } finally {
      setLoading(false)
    }
  }, [])

  return { teams, setTeams, loading, error, fetchTeams }
}
