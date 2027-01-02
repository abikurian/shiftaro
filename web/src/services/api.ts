import { ApiError, type BackendUser, type PublicUserRole } from '../types/auth'
import type { WorkerJob, WorkerJobFilters, WorkerJobPage } from '../types/job'
import type { WorkerProfile, WorkerProfilePayload } from '../types/profile'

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

export function fetchWorkerJobs(
  idToken: string,
  filters: WorkerJobFilters = {},
): Promise<WorkerJobPage> {
  const params = new URLSearchParams()
  if (filters.search?.trim()) params.set('search', filters.search.trim())
  if (filters.category) params.set('category', filters.category)
  if (filters.district?.trim()) params.set('district', filters.district.trim())
  if (filters.locality?.trim()) params.set('locality', filters.locality.trim())
  if (filters.min_wage?.trim()) params.set('min_wage', filters.min_wage.trim())
  if (filters.max_wage?.trim()) params.set('max_wage', filters.max_wage.trim())
  if (filters.shift_date?.trim()) params.set('shift_date', filters.shift_date.trim())
  if (filters.sort) params.set('sort', filters.sort)
  if (filters.page) params.set('page', String(filters.page))
  if (filters.page_size) params.set('page_size', String(filters.page_size))

  const qs = params.toString()
  return request<WorkerJobPage>(`/workers/jobs${qs ? `?${qs}` : ''}`, idToken, {
    method: 'GET',
  })
}

export function fetchWorkerJobDetail(
  idToken: string,
  jobId: string,
): Promise<WorkerJob> {
  return request<WorkerJob>(
    `/workers/jobs/${encodeURIComponent(jobId)}`,
    idToken,
    { method: 'GET' },
  )
}

export function fetchWorkerProfile(idToken: string): Promise<WorkerProfile> {
  return request<WorkerProfile>('/workers/me/profile', idToken, {
    method: 'GET',
  })
}

export function saveWorkerProfile(
  idToken: string,
  payload: WorkerProfilePayload,
): Promise<WorkerProfile> {
  return request<WorkerProfile>('/workers/me/profile', idToken, {
    method: 'PUT',
    body: JSON.stringify(payload),
  })
}
