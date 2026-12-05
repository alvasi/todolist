import { useEffect, useState } from 'react'
import {
    BrowserRouter as Router,
    Routes,
    Route,
    Navigate,
} from 'react-router-dom'
import Register from './pages/Register'
import Login from './pages/Login'
import Dashboard from './pages/Dashboard'
import './App.css'

function App() {
    // Protected Route: prefer server session via /api/me; fall back to clearing stale localStorage
    const ProtectedRoute = ({ children }) => {
        const [status, setStatus] = useState('loading')

        useEffect(() => {
            let cancelled = false
            ;(async () => {
                try {
                    const response = await fetch('/api/me', {
                        credentials: 'include',
                    })
                    if (cancelled) return
                    if (response.ok) {
                        const data = await response.json()
                        if (data.user) {
                            localStorage.setItem('user', JSON.stringify(data.user))
                        }
                        setStatus('ok')
                    } else {
                        localStorage.removeItem('user')
                        setStatus('denied')
                    }
                } catch {
                    if (!cancelled) {
                        // Network error: keep local cache only as last resort
                        setStatus(
                            localStorage.getItem('user') ? 'ok' : 'denied'
                        )
                    }
                }
            })()
            return () => {
                cancelled = true
            }
        }, [])

        if (status === 'loading') {
            return <div>Loading...</div>
        }
        if (status === 'denied') {
            return <Navigate to="/login" replace />
        }
        return children
    }

    return (
        <>
            <Router>
                <div className="App">
                    <Routes>
                        <Route
                            path="/"
                            element={<Navigate to="/login" replace />}
                        />
                        <Route path="/register" element={<Register />} />
                        <Route path="/login" element={<Login />} />
                        <Route
                            path="/dashboard"
                            element={
                                <ProtectedRoute>
                                    <Dashboard />
                                </ProtectedRoute>
                            }
                        />
                    </Routes>
                </div>
            </Router>
        </>
    )
}

export default App
