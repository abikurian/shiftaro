export type JobCategory =
  | 'catering'
  | 'photography'
  | 'videography'
  | 'event_management'
  | 'hospitality'
  | 'decoration'
  | 'other'

export type WorkerJobSort = 'upcoming' | 'highest_wage' | 'recent'

export const JOB_CATEGORIES: ReadonlyArray<{ value: JobCategory; label: string }> = [
  { value: 'catering', label: 'Catering' },
  { value: 'photography', label: 'Photography' },
  { value: 'videography', label: 'Videography' },
  { value: 'event_management', label: 'Event management' },
  { value: 'hospitality', label: 'Hospitality' },
  { value: 'decoration', label: 'Decoration' },
  { value: 'other', label: 'Other' },
]

export const JOB_SORT_OPTIONS: ReadonlyArray<{ value: WorkerJobSort; label: string }> = [
  { value: 'upcoming', label: 'Upcoming shifts first' },
  { value: 'highest_wage', label: 'Highest wage first' },
  { value: 'recent', label: 'Recently posted' },
]

export interface WorkerJob {
  id: string
  title: string
  category: JobCategory
  description: string
  district: string
  locality: string
  venue: string | null
  shift_start: string
  shift_end: string
  wage_per_shift: string
  vacancies: number
  required_skills: string[]
  minimum_experience_months: number
  status: 'open' | 'closed' | 'cancelled'
  employer_business_name: string
  created_at: string
  updated_at: string
}

export interface WorkerJobPage {
  items: WorkerJob[]
  total: number
  page: number
  page_size: number
}

export interface WorkerJobFilters {
  search?: string
  category?: JobCategory | ''
  district?: string
  locality?: string
  min_wage?: string
  max_wage?: string
  shift_date?: string
  sort?: WorkerJobSort
  page?: number
  page_size?: number
}
