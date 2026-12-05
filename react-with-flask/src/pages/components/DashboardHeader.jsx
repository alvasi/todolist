import React from 'react'

function DashboardHeader({ user, onAddTask, onFilter, onSort, onLogout, onRefresh }) {
  return (
    <header className="dashboard-header">
      <div className="header-left">
        <p className="app-wordmark">time to lock in</p>
        <h1>Welcome, {user.alias || user.username}</h1>
      </div>
      <div className="header-right">
        {onRefresh && (
          <button type="button" onClick={onRefresh} className="btn-refresh">
            Refresh
          </button>
        )}
        <button type="button" onClick={onAddTask} className="btn-add">
          + Add task
        </button>
        <button type="button" onClick={onFilter} className="btn-filter">
          Filter
        </button>
        <button type="button" onClick={onSort} className="btn-sort">
          Sort
        </button>
        <button type="button" onClick={onLogout} className="btn-logout">
          Logout
        </button>
      </div>
    </header>
  )
}

export default DashboardHeader
