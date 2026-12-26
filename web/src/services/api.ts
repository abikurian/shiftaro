import { ApiError, type BackendUser, type PublicUserRole } from '../types/auth'

const API_BASE = '/api'

async function parseErrorDetail(response: Response): Promise<string> {
  try {
    const body = (await response.json()) as { detail?: unknown }
    if (typeof body.detail === 'string') {
      return body.detail
    }
    if (Array.isArray(body.detail) && body.detail.length > 0) {
      const first = body.detail[0] as { msg?: string }
      if (typeof first.msg === 'string') {
        return first.msg
      }
    }
  } catch {
    // Non-JSON response body
  }
  return `Request failed with status ${response.status}.`
}

async function request<T>(
  path: string,
  idToken: string,
  options: RequestInit = {},
): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      Authorization: `Bearer ${idToken}`,
      ...(options.headers ?? {}),
    },
  })

  if (!response.ok) {
    const message = await parseErrorDetail(response)
    throw new ApiError(response.status, message)
  }

  return (await response.json()) as T
}

export function fetchCurrentBackendUser(idToken: string): Promise<BackendUser> {
  return request<BackendUser>('/auth/firebase/me', idToken, {
    method: 'GET',
  })
}

export function onboardBackendUser(
  idToken: string,
  role: PublicUserRole,
): Promise<BackendUser> {
  return request<BackendUser>('/auth/firebase/onboard', idToken, {
    method: 'POST',
    body: JSON.stringify({ role }),
  })
}
