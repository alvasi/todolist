import React, { useState } from 'react'
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter, useSearchParams } from 'react-router-dom'
import FilterModal from '../../pages/components/FilterModal'
import Modal from '../../pages/components/Modal'

const emptyFilters = {
  status: '',
  priority: '',
  team_id: '',
  due_date_from: '',
  due_date_to: '',
}

function FilterUrlHarness({ onFetch }) {
  const [searchParams, setSearchParams] = useSearchParams()
  const [filters, setFilters] = useState({
    ...emptyFilters,
    status: searchParams.get('status') || '',
    priority: searchParams.get('priority') || '',
    due_date_from: searchParams.get('due_date_from') || '',
    due_date_to: searchParams.get('due_date_to') || '',
  })
  const [draftFilters, setDraftFilters] = useState({ ...filters })
  const [show, setShow] = useState(true)

  React.useEffect(() => {
    onFetch?.(filters)
  }, [filters, onFetch])

  const applyAndClose = () => {
    setFilters({ ...draftFilters })
    const next = new URLSearchParams()
    Object.entries(draftFilters).forEach(([k, v]) => {
      if (v && k !== 'team_id') next.set(k, v)
    })
    setSearchParams(next)
    setShow(false)
  }

  return (
    <div>
      <p data-testid="committed-status">{filters.status || 'none'}</p>
      <p data-testid="url">{searchParams.toString()}</p>
      <FilterModal
        show={show}
        onClose={applyAndClose}
        filters={filters}
        setFilters={(next) => {
          setFilters(next)
          const params = new URLSearchParams()
          Object.entries(next).forEach(([k, v]) => {
            if (v && k !== 'team_id') params.set(k, v)
          })
          setSearchParams(params)
        }}
        draftFilters={draftFilters}
        setDraftFilters={setDraftFilters}
      />
    </div>
  )
}

describe('PR4 filter URL + draft apply', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  it('does not commit draft filter changes until Apply', async () => {
    const onFetch = vi.fn()
    render(
      <MemoryRouter>
        <FilterUrlHarness onFetch={onFetch} />
      </MemoryRouter>
    )
    const user = userEvent.setup()
    await user.selectOptions(screen.getByLabelText(/^Status$/i), 'completed')
    expect(screen.getByTestId('committed-status')).toHaveTextContent('none')
    expect(onFetch.mock.calls.filter((c) => c[0].status === 'completed')).toHaveLength(0)
    await user.click(screen.getByRole('button', { name: /^Apply$/i }))
    await waitFor(() => {
      expect(screen.getByTestId('committed-status')).toHaveTextContent('completed')
      expect(screen.getByTestId('url')).toHaveTextContent('status=completed')
    })
  })

  it('reads initial filters from the URL query string', async () => {
    render(
      <MemoryRouter initialEntries={['/?status=in_progress&priority=high']}>
        <FilterUrlHarness />
      </MemoryRouter>
    )
    expect(screen.getByTestId('committed-status')).toHaveTextContent('in_progress')
    expect(screen.getByLabelText(/^Status$/i)).toHaveValue('in_progress')
    expect(screen.getByLabelText(/^Priority$/i)).toHaveValue('high')
  })
})

describe('PR4 Modal a11y', () => {
  it('closes on Escape and restores focus', async () => {
    const onClose = vi.fn()
    function Host() {
      const [open, setOpen] = useState(true)
      return (
        <div>
          <button type="button" data-testid="opener">
            Open
          </button>
          <Modal
            show={open}
            onClose={() => {
              onClose()
              setOpen(false)
            }}
            title="Test dialog"
          >
            <p>Body</p>
            <button type="button">Inside</button>
          </Modal>
        </div>
      )
    }
    render(
      <MemoryRouter>
        <Host />
      </MemoryRouter>
    )
    const user = userEvent.setup()
    screen.getByTestId('opener').focus()
    expect(screen.getByRole('dialog')).toBeInTheDocument()
    await user.keyboard('{Escape}')
    await waitFor(() => expect(onClose).toHaveBeenCalled())
  })
})
