import React, { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import eyeOff from "../assets/eyeOff.svg"
import eye from '../assets/eye.svg'
import '../assets/Auth.css'
import { useAuth } from '../auth/AuthProvider'

function Login() {
    const [username, setUsername] = useState('')
    const [password, setPassword] = useState('')
    const [type, setType] = useState('password')
    const [icon, setIcon] = useState(eyeOff)
    const [message, setMessage] = useState('')
    const [messageType, setMessageType] = useState('')
    const [isLoading, setIsLoading] = useState(false)
    const navigate = useNavigate()
    const { login } = useAuth()

    const handleToggle = () => {
        if (type === 'password') {
            setIcon(eye);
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

        try {
            const trimmedUsername = username.trim()
            if (!trimmedUsername || !password) {
                setIsLoading(false)
                return
            }

            setMessageType('')

            const { response, data } = await login(trimmedUsername, password)

            if (response.ok) {
                navigate('/dashboard')
            } else {
                setMessage(data?.message || 'Login failed')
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
        <div className="login-container">
            <p className="app-wordmark">time to lock in</p>
            <h2>Login</h2>
            <form onSubmit={handleSubmit}>
                <div className="form-group">
                    <label htmlFor="username">Username</label>
                    <input
                        id="username"
                        name="username"
                        type="text"
                        value={username}
                        onChange={(e) => setUsername(e.target.value)}
                        required
                        autoComplete="username"
                    />
                </div>
                <div className="form-group login-password-group">
                    <label htmlFor="password">Password</label>
                    <div className="login-password-wrapper">
                        <input
                            id="password"
                            name="password"
                            type={type}
                            value={password}
                            onChange={(e) => setPassword(e.target.value)}
                            required
                            autoComplete="current-password"
                        />
                        <button
                            type="button"
                            className="login-password-toggle"
                            onClick={handleToggle}
                            aria-label="Toggle password visibility"
                        >
                            <img src={icon} alt="" />
                        </button>
                    </div>
                </div>
                <button type="submit" disabled={isLoading}>
                    {isLoading ? 'Logging in...' : 'Login'}
                </button>
                {message && <div className={`message ${messageType === 'success' ? 'success' : 'error'}`}>{message}</div>}
            </form>
            <p>
                Don't have an account?{' '}
                <a
                    href="/register"
                    onClick={(e) => {
                        e.preventDefault()
                        navigate('/register')
                    }}
                >
                    Register here
                </a>
            </p>
        </div>
    )
}

export default Login