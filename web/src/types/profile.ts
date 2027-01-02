export interface WorkerProfile {
  user_id: string
  full_name: string
  phone: string | null
  district: string
  locality: string
  skills: string[]
  experience_months: number
  bio: string | null
  created_at: string
  updated_at: string
}

export interface WorkerProfilePayload {
  full_name: string
  phone: string | null
  district: string
  locality: string
  skills: string[]
  experience_months: number
  bio: string | null
}
