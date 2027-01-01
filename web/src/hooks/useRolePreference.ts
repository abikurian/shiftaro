import { useSearchParams } from 'react-router-dom'

// Only a default for the onboarding form. Existing accounts use their backend role.
export function useRolePreference() {
  const [params] = useSearchParams()
  const value = params.get('role')
  const role = value === 'worker' || value === 'employer' ? value : null
  return { role, query: role ? '?role=' + role : '' } as const
}
