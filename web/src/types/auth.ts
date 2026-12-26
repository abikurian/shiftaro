export type PublicUserRole = 'worker' | 'employer'
export type UserRole = PublicUserRole | 'admin'

export interface BackendUser {
  id: string
  email: string
  role: UserRole
  is_active: boolean
  email_verified_at: string | null
  created_at: string
  updated_at: string
}

export class ApiError extends Error {
  status: number

  constructor(status: number, message: string) {
    super(message)
    this.name = 'ApiError'
    this.status = status
  }
}
