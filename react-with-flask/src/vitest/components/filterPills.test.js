import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest'
import { activePillFromFilters, filtersFromPill } from '../../pages/components/FilterPills'

describe('FilterPills mapping', () => {
  beforeEach(() => {
    vi.useFakeTimers()
    vi.setSystemTime(new Date('2026-12-05T12:00:00Z'))
  })
  afterEach(() => {
    vi.useRealTimers()
  })

  it('maps All / priority / completed pills to filters', () => {
    expect(filtersFromPill('all')).toMatchObject({
      status: '',
      priority: '',
      due_date_from: '',
      due_date_to: '',
    })
    expect(filtersFromPill('high').priority).toBe('high')
    expect(filtersFromPill('completed').status).toBe('completed')
  })

  it('maps Today and Upcoming to due-date filters', () => {
    expect(filtersFromPill('today')).toEqual({
      status: '',
      priority: '',
      team_id: '',
      due_date_from: '2026-12-05',
      due_date_to: '2026-12-05',
    })
    expect(filtersFromPill('upcoming').due_date_from).toBe('2026-12-06')
  })

  it('detects active pill from committed filters', () => {
    expect(activePillFromFilters(filtersFromPill('all'))).toBe('all')
    expect(activePillFromFilters(filtersFromPill('high'))).toBe('high')
    expect(activePillFromFilters(filtersFromPill('today'))).toBe('today')
  })
})
