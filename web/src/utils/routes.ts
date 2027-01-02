import type { UserRole } from '../types/auth'

export function getDefaultAuthenticatedRoute(role?: UserRole): string {
  if (role === 'worker') {
    return '/worker/jobs'
  }
  return '/account'
}
