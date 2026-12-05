/**
 * Shared fetch wrapper: credentials include, JSON, 401 hook.
 */

export async function apiFetch(path, options = {}) {
  const headers = {
    'Content-Type': 'application/json',
    ...(options.headers || {}),
  }
  const response = await fetch(path, {
    credentials: 'include',
    ...options,
    headers,
  })
  return response
}

export async function apiJson(path, options = {}) {
  const response = await apiFetch(path, options)
  const data = await response.json().catch(() => null)
  return { response, data }
}
