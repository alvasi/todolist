import React from 'react'
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import Dashboard from '../../pages/Dashboard'
import { AuthProvider } from '../../auth/AuthProvider'

const mockNavigate = vi.fn()
vi.mock('react-router-dom', async () => {
  const actual = await vi.importActual('react-router-dom')
  return {
    ...actual,
    useNavigate: () => mockNavigate,
  }
})

function renderDashboard() {
  return render(
    <MemoryRouter>
      <AuthProvider>
        <Dashboard />
      </AuthProvider>
    </MemoryRouter>
  )
}

describe('Dashboard', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    localStorage.setItem(
      'user',
      JSON.stringify({ id: 'u1', username: 'alva', alias: 'Alva', colour: '#000' })
    )
    global.fetch = vi.fn(async (url) => {
      const path = String(url)
      if (path.includes('/api/me')) {
        return {
          ok: true,
          status: 200,
          json: async () => ({
            user: { id: 'u1', username: 'alva', alias: 'Alva', colour: '#000' },
          }),
        }
      }
      if (path.includes('/api/todos')) {
        return {
          ok: true,
          status: 200,
          json: async () => ({
            tasks: [
              {
                id: 't1',
                title: 'Sample task',
                description: 'Desc',
                task_status: 'not_started',
                task_priority: 'medium',
                due_date: '2026-01-01',
                permission: 'owner',
              },
            ],
          }),
        }
      }
      return { ok: true, status: 200, json: async () => ({}) }
    })
  })

  it('renders wordmark, My Tasks, pills, and tasks', async () => {
    renderDashboard()
    await waitFor(() => {
      expect(screen.getByText('time to lock in')).toBeInTheDocument()
    })
    expect(screen.getByRole('heading', { name: /My Tasks/i })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /^\+ Add task$/i })).toBeInTheDocument()
    expect(screen.getByRole('button', { name: /^All$/i })).toBeInTheDocument()
    expect(screen.getByRole('navigation', { name: /Primary/i })).toBeInTheDocument()
    await waitFor(() => {
      expect(screen.getByText('Sample task')).toBeInTheDocument()
    })
    expect(screen.getByRole('button', { name: /Delete task/i })).toBeInTheDocument()
  })

  it('shows empty state when no tasks', async () => {
    global.fetch = vi.fn(async (url) => {
      const path = String(url)
      if (path.includes('/api/me')) {
        return {
          ok: true,
          status: 200,
          json: async () => ({
            user: { id: 'u1', username: 'alva', alias: 'Alva', colour: '#000' },
          }),
        }
      }
      return {
        ok: true,
        status: 200,
        json: async () => ({ tasks: [] }),
      }
    })
    renderDashboard()
    await waitFor(() => {
      expect(screen.getByText(/Nothing here yet/i)).toBeInTheDocument()
    })
  })
})
