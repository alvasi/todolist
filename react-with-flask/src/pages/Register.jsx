import React, { useState, useRef, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import eyeOff from '../assets/eyeOff.svg'
import eye from '../assets/eye.svg'
import '../assets/Dashboard.css'
import '../assets/Auth.css'
import BrandMark from './components/BrandMark'

function Register() {
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [type, setType] = useState('password')
  const [icon, setIcon] = useState(eyeOff)
  const [alias, setAlias] = useState('')
  const [message, setMessage] = useState('')
  const [messageType, setMessageType] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const navigate = useNavigate()
  const timerRef = useRef(null)

  useEffect(() => {
    return () => {
      if (timerRef.current) clearTimeout(timerRef.current)
    }
  }, [])

  const handleToggle = () => {
    if (type === 'password') {
      setIcon(eye)
      setType('text')
    } else {
      setIcon(eyeOff)
      setType('password')
    }
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setIsLoading(true)
    setMessage('')
    setMessageType('')

    try {
      const response = await fetch('/api/register', {
        method: 'POST',
        credentials: 'include',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          username: username.trim(),
          password,
          alias: alias?.trim?.() ? alias.trim() : alias,
        }),
      })

      const data = await response.json()

      if (response.ok) {
        setMessage('Registration successful! Redirecting to login...')
        setMessageType('success')
        timerRef.current = setTimeout(() => navigate('/login'), 2000)
      } else {
        setMessage(data.message || 'Registration failed')
        setMessageType('error')
      }
    } catch (error) {
      console.error('Error:', error)
      setMessage('Network error. Please try again.')
      setMessageType('error')
    } finally {
      setIsLoading(false)
    }
  }

  return (
    <div className="auth-screen">
      <div className="auth-panel register-container">
        <div className="auth-brand">
          <BrandMark />
          <p className="app-wordmark">time to lock in</p>
        </div>
        <h2>Register</h2>
        <form onSubmit={handleSubmit}>
          <div className="form-group">
            <label htmlFor="username">Username</label>
            <input
              type="text"
              id="username"
              name="username"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              required
              autoComplete="username"
            />
          </div>

          <div className="form-group register-password-group">
            <label htmlFor="password">Password</label>
            <div className="register-password-wrapper">
              <input
                type={type}
                id="password"
                name="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
                autoComplete="new-password"
              />
              <button
                type="button"
                className="register-password-toggle"
                onClick={handleToggle}
                aria-label="Toggle password visibility"
              >
                <img src={icon} alt="" />
              </button>
            </div>
          </div>

          <div className="form-group">
            <label htmlFor="alias">Display name</label>
            <input
              type="text"
              id="alias"
              name="alias"
              value={alias}
              onChange={(e) => setAlias(e.target.value)}
              autoComplete="nickname"
            />
          </div>

          <button type="submit" disabled={isLoading}>
            {isLoading ? 'Registering...' : 'Register'}
          </button>

          {message && (
            <div className={`message ${messageType === 'success' ? 'success' : 'error'}`}>
              {message}
            </div>
          )}
        </form>
        <p className="auth-footer">
          Already have an account?{' '}
          <a
            href="/login"
            onClick={(e) => {
              e.preventDefault()
              navigate('/login')
            }}
          >
            Login here
          </a>
        </p>
      </div>
    </div>
  )
}

export default Register
