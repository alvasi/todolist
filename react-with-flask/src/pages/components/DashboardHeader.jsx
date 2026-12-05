import React from 'react'
import BrandMark from './BrandMark'

function DashboardHeader({ user, onLogout, onMenu }) {
  return (
    <header className="dashboard-header">
      <div className="header-brand">
        <BrandMark />
        <p className="app-wordmark">time to lock in</p>
      </div>
      <div className="header-right">
        {user?.alias || user?.username ? (
          <span className="header-user" title={user.username}>
            {user.alias || user.username}
          </span>
        ) : null}
        {onMenu ? (
          <button type="button" className="header-icon-btn" onClick={onMenu} aria-label="Menu">
            Menu
          </button>
        ) : null}
        <button type="button" className="header-text-btn" onClick={onLogout}>
          Logout
        </button>
      </div>
    </header>
  )
}

export default DashboardHeader
