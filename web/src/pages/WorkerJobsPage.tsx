import { useCallback, useEffect, useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { Alert } from '../components/Alert'
import { WorkerLayout } from '../components/WorkerLayout'
import { useAuth } from '../hooks/useAuth'
import { fetchWorkerJobs } from '../services/api'
import { getFreshIdToken } from '../services/firebaseAuth'
import { ApiError } from '../types/auth'
import {
  JOB_CATEGORIES,
  JOB_SORT_OPTIONS,
  type JobCategory,
  type WorkerJobPage,
  type WorkerJobSort,
} from '../types/job'
import {
  formatCategoryLabel,
  formatCurrencyINR,
  formatExperience,
  formatShiftDateIST,
  formatShiftTimeRangeIST,
  formatVacancies,
} from '../utils/formatters'

const PAGE_SIZE = 10

interface FilterDraft {
  search: string
  category: JobCategory | ''
  district: string
  locality: string
  minWage: string
  maxWage: string
  shiftDate: string
}

const EMPTY_FILTERS: FilterDraft = {
  search: '',
  category: '',
  district: '',
  locality: '',
  minWage: '',
  maxWage: '',
  shiftDate: '',
}

export function WorkerJobsPage() {
  const { firebaseUser, logout } = useAuth()
  const [draft, setDraft] = useState<FilterDraft>(EMPTY_FILTERS)
  const [applied, setApplied] = useState<FilterDraft>(EMPTY_FILTERS)
  const [sort, setSort] = useState<WorkerJobSort>('upcoming')
  const [page, setPage] = useState(1)
  const [filtersOpen, setFiltersOpen] = useState(false)

  const [data, setData] = useState<WorkerJobPage | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState<string | null>(null)
  const [validationError, setValidationError] = useState<string | null>(null)
  const [sessionExpired, setSessionExpired] = useState(false)

  const loadJobs = useCallback(
    async (
      activeFilters: FilterDraft,
      activeSort: WorkerJobSort,
      activePage: number,
      forceTokenRefresh = false,
    ) => {
      if (!firebaseUser) return
      setLoading(true)
      setError(null)
      setSessionExpired(false)
      try {
        const token = await getFreshIdToken(firebaseUser, forceTokenRefresh)
        const result = await fetchWorkerJobs(token, {
          search: activeFilters.search,
          category: activeFilters.category,
          district: activeFilters.district,
          locality: activeFilters.locality,
          min_wage: activeFilters.minWage,
          max_wage: activeFilters.maxWage,
          shift_date: activeFilters.shiftDate,
          sort: activeSort,
          page: activePage,
          page_size: PAGE_SIZE,
        })
        setData(result)
      } catch (err) {
        if (err instanceof ApiError && err.status === 401) {
          if (!forceTokenRefresh) {
            try {
              const refreshed = await getFreshIdToken(firebaseUser, true)
              const result = await fetchWorkerJobs(refreshed, {
                search: activeFilters.search,
                category: activeFilters.category,
                district: activeFilters.district,
                locality: activeFilters.locality,
                min_wage: activeFilters.minWage,
                max_wage: activeFilters.maxWage,
                shift_date: activeFilters.shiftDate,
                sort: activeSort,
                page: activePage,
                page_size: PAGE_SIZE,
              })
              setData(result)
              return
            } catch {
              setSessionExpired(true)
              setError('Your session has expired. Please sign in again.')
              return
            }
          }
          setSessionExpired(true)
          setError('Your session has expired. Please sign in again.')
        } else if (err instanceof ApiError) {
          setError(err.message)
        } else {
          setError('Could not load open shifts right now. Please try again.')
        }
      } finally {
        setLoading(false)
      }
    },
    [firebaseUser],
  )

  useEffect(() => {
    void loadJobs(applied, sort, page)
  }, [applied, sort, page, loadJobs])

  function handleApply(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setValidationError(null)
    const minVal = draft.minWage.trim() ? Number(draft.minWage) : null
    const maxVal = draft.maxWage.trim() ? Number(draft.maxWage) : null
    if (minVal !== null && (!Number.isFinite(minVal) || minVal <= 0)) {
      setValidationError('Minimum wage must be greater than zero.')
      return
    }
    if (maxVal !== null && (!Number.isFinite(maxVal) || maxVal <= 0)) {
      setValidationError('Maximum wage must be greater than zero.')
      return
    }
    if (minVal !== null && maxVal !== null && minVal > maxVal) {
      setValidationError('Minimum wage cannot exceed maximum wage.')
      return
    }
    setPage(1)
    setApplied({ ...draft })
  }

  function handleClear() {
    setValidationError(null)
    setDraft(EMPTY_FILTERS)
    setApplied(EMPTY_FILTERS)
    setSort('upcoming')
    setPage(1)
  }

  const hasActiveFilters = Boolean(
    applied.search.trim() ||
      applied.category ||
      applied.district.trim() ||
      applied.locality.trim() ||
      applied.minWage.trim() ||
      applied.maxWage.trim() ||
      applied.shiftDate.trim(),
  )

  const totalPages = data ? Math.max(1, Math.ceil(data.total / data.page_size)) : 1

  const inputClass =
    'min-h-11 w-full rounded-sm border border-[#C7CDC5] bg-white px-3 text-sm text-[#1B2421] placeholder:text-[#68746E] focus:border-[#14352B] focus:outline-none focus:ring-1 focus:ring-[#14352B]'

  return (
    <WorkerLayout>
      <div className="max-w-3xl">
        <h1 className="text-3xl font-bold tracking-[-0.03em] text-[#14352B] sm:text-4xl lg:text-5xl">
          Open shifts
        </h1>
        <p className="mt-2.5 text-base leading-relaxed text-[#4F5A55]">
          Upcoming event and hospitality shifts with remaining vacancies. All
          times are shown in IST.
        </p>
      </div>

      <form onSubmit={handleApply} className="mt-8 border-y border-[#D8D2C6] py-5">
        <div className="grid gap-3 md:grid-cols-[1fr_220px_auto_auto]">
          <div>
            <label htmlFor="job-search" className="sr-only">
              Search shifts by title, description, or skill
            </label>
            <input
              id="job-search"
              type="search"
              maxLength={100}
              value={draft.search}
              onChange={(e) => setDraft((prev) => ({ ...prev, search: e.target.value }))}
              placeholder="Search title, description, or skill"
              className={inputClass}
            />
          </div>

          <div>
            <label htmlFor="job-sort" className="sr-only">
              Sort shifts
            </label>
            <select
              id="job-sort"
              value={sort}
              onChange={(e) => {
                setSort(e.target.value as WorkerJobSort)
                setPage(1)
              }}
              className={inputClass}
            >
              {JOB_SORT_OPTIONS.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
          </div>

          <button
            type="button"
            onClick={() => setFiltersOpen((prev) => !prev)}
            aria-expanded={filtersOpen}
            className="inline-flex min-h-11 items-center justify-center rounded-sm border border-[#C7CDC5] bg-white px-4 text-sm font-medium text-[#14352B] transition-colors hover:border-[#14352B]"
          >
            {filtersOpen ? 'Hide filters' : 'Filters'}
          </button>

          <button
            type="submit"
            className="inline-flex min-h-11 items-center justify-center rounded-sm bg-[#14352B] px-5 text-sm font-semibold text-[#F7F4EE] transition-colors hover:bg-[#0E2720]"
          >
            Search
          </button>
        </div>

        {filtersOpen && (
          <div className="mt-4 grid gap-3 border-t border-[#D8D2C6] pt-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
            <div>
              <label
                htmlFor="filter-category"
                className="mb-1 block text-xs font-medium text-[#4F5A55]"
              >
                Category
              </label>
              <select
                id="filter-category"
                value={draft.category}
                onChange={(e) =>
                  setDraft((prev) => ({
                    ...prev,
                    category: e.target.value as JobCategory | '',
                  }))
                }
                className={inputClass}
              >
                <option value="">All categories</option>
                {JOB_CATEGORIES.map((cat) => (
                  <option key={cat.value} value={cat.value}>
                    {cat.label}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label
                htmlFor="filter-district"
                className="mb-1 block text-xs font-medium text-[#4F5A55]"
              >
                District
              </label>
              <input
                id="filter-district"
                type="text"
                maxLength={80}
                value={draft.district}
                onChange={(e) =>
                  setDraft((prev) => ({ ...prev, district: e.target.value }))
                }
                placeholder="e.g. Ernakulam"
                className={inputClass}
              />
            </div>

            <div>
              <label
                htmlFor="filter-locality"
                className="mb-1 block text-xs font-medium text-[#4F5A55]"
              >
                Locality
              </label>
              <input
                id="filter-locality"
                type="text"
                maxLength={120}
                value={draft.locality}
                onChange={(e) =>
                  setDraft((prev) => ({ ...prev, locality: e.target.value }))
                }
                placeholder="e.g. Kakkanad"
                className={inputClass}
              />
            </div>

            <div>
              <label
                htmlFor="filter-min-wage"
                className="mb-1 block text-xs font-medium text-[#4F5A55]"
              >
                Min wage (INR)
              </label>
              <input
                id="filter-min-wage"
                type="number"
                min="1"
                step="0.01"
                value={draft.minWage}
                onChange={(e) =>
                  setDraft((prev) => ({ ...prev, minWage: e.target.value }))
                }
                placeholder="500"
                className={inputClass}
              />
            </div>

            <div>
              <label
                htmlFor="filter-max-wage"
                className="mb-1 block text-xs font-medium text-[#4F5A55]"
              >
                Max wage (INR)
              </label>
              <input
                id="filter-max-wage"
                type="number"
                min="1"
                step="0.01"
                value={draft.maxWage}
                onChange={(e) =>
                  setDraft((prev) => ({ ...prev, maxWage: e.target.value }))
                }
                placeholder="5000"
                className={inputClass}
              />
            </div>

            <div>
              <label
                htmlFor="filter-date"
                className="mb-1 block text-xs font-medium text-[#4F5A55]"
              >
                Shift date (IST)
              </label>
              <input
                id="filter-date"
                type="date"
                value={draft.shiftDate}
                onChange={(e) =>
                  setDraft((prev) => ({ ...prev, shiftDate: e.target.value }))
                }
                className={inputClass}
              />
            </div>
          </div>
        )}

        {(validationError || hasActiveFilters) && (
          <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
            <div className="text-sm text-[#9F2D20]" role={validationError ? 'alert' : undefined}>
              {validationError}
            </div>
            {hasActiveFilters && (
              <button
                type="button"
                onClick={handleClear}
                className="inline-flex min-h-10 items-center text-sm font-semibold text-[#14352B] underline underline-offset-4 hover:no-underline"
              >
                Clear all filters
              </button>
            )}
          </div>
        )}
      </form>

      <div className="mt-6">
        {error && (
          <div className="mb-6 space-y-3">
            <Alert variant="error">{error}</Alert>
            <div className="flex flex-wrap gap-3">
              {sessionExpired ? (
                <button
                  type="button"
                  onClick={() => void logout()}
                  className="inline-flex min-h-11 items-center rounded-sm bg-[#14352B] px-5 text-sm font-semibold text-[#F7F4EE]"
                >
                  Sign in again
                </button>
              ) : (
                <button
                  type="button"
                  onClick={() => void loadJobs(applied, sort, page)}
                  className="inline-flex min-h-11 items-center rounded-sm border border-[#14352B] px-5 text-sm font-semibold text-[#14352B]"
                >
                  Try again
                </button>
              )}
            </div>
          </div>
        )}

        {loading ? (
          <div className="py-12" role="status">
            <p className="text-sm font-medium text-[#4F5A55]">Loading open shifts...</p>
          </div>
        ) : data && data.items.length === 0 ? (
          <div className="border-b border-[#D8D2C6] py-14">
            <h2 className="text-xl font-semibold text-[#14352B]">
              No shifts match your search
            </h2>
            <p className="mt-2 max-w-md text-sm leading-relaxed text-[#4F5A55]">
              {hasActiveFilters
                ? 'Try clearing or loosening your filters to see other available shifts.'
                : 'There are no open upcoming shifts right now. Check back soon.'}
            </p>
            {hasActiveFilters && (
              <button
                type="button"
                onClick={handleClear}
                className="mt-5 inline-flex min-h-11 items-center rounded-sm bg-[#14352B] px-5 text-sm font-semibold text-[#F7F4EE] hover:bg-[#0E2720]"
              >
                Clear filters
              </button>
            )}
          </div>
        ) : (
          data && (
            <>
              <div className="mb-2 flex items-center justify-between text-sm text-[#4F5A55]">
                <p>
                  {data.total === 1
                    ? '1 open shift'
                    : `${data.total} open shifts`}
                </p>
                {totalPages > 1 && (
                  <p>
                    Page {data.page} of {totalPages}
                  </p>
                )}
              </div>

              <ul className="divide-y divide-[#D8D2C6] border-b border-[#D8D2C6]">
                {data.items.map((job) => (
                  <li key={job.id}>
                    <Link
                      to={`/worker/jobs/${job.id}`}
                      className="group grid gap-3 py-4 transition-colors hover:bg-[#EFEAE1]/50 md:grid-cols-[1fr_210px] md:items-center md:gap-6 md:px-3 lg:grid-cols-[1fr_210px_auto]"
                    >
                      <div className="min-w-0">
                        <div className="flex flex-wrap items-baseline gap-x-2.5 gap-y-0.5">
                          <span className="text-[11px] font-semibold uppercase tracking-[0.08em] text-[#4F5A55]">
                            {formatCategoryLabel(job.category)}
                          </span>
                          <span className="text-xs text-[#4F5A55]">
                            {formatExperience(job.minimum_experience_months)}
                          </span>
                        </div>
                        <h2 className="mt-0.5 text-lg font-bold text-[#14352B] group-hover:underline group-hover:underline-offset-4 sm:text-xl">
                          {job.title}
                        </h2>
                        <p className="mt-0.5 text-sm font-medium text-[#1B2421]">
                          {job.employer_business_name}
                          <span className="mx-2 text-[#9AA098]" aria-hidden="true">
                            ·
                          </span>
                          <span className="font-normal text-[#4F5A55]">
                            {job.locality}, {job.district}
                          </span>
                        </p>

                        {job.required_skills.length > 0 && (
                          <ul
                            aria-label="Required skills"
                            className="mt-2 flex flex-wrap gap-1.5"
                          >
                            {job.required_skills.map((skill) => (
                              <li
                                key={skill}
                                className="rounded-sm border border-[#D8D2C6] bg-[#EFEAE1]/60 px-2 py-0.5 text-xs font-medium capitalize text-[#1B2421]"
                              >
                                {skill}
                              </li>
                            ))}
                          </ul>
                        )}
                      </div>

                      <div className="flex flex-wrap items-baseline gap-x-4 gap-y-0.5 md:flex-col md:items-end md:gap-0.5 md:text-right">
                        <p className="text-xl font-bold tabular-nums text-[#14352B]">
                          {formatCurrencyINR(job.wage_per_shift)}
                          <span className="ml-1 text-xs font-normal text-[#4F5A55]">
                            / shift
                          </span>
                        </p>
                        <p className="text-xs font-medium text-[#1B2421]">
                          {formatShiftDateIST(job.shift_start)}
                        </p>
                        <p className="text-xs text-[#4F5A55]">
                          {formatShiftTimeRangeIST(job.shift_start, job.shift_end)}
                        </p>
                        <p className="text-xs font-semibold text-[#14352B]">
                          {formatVacancies(job.vacancies)}
                        </p>
                      </div>

                      <div className="md:col-span-2 lg:col-span-1 lg:flex lg:justify-end">
                        <span className="inline-flex min-h-10 items-center justify-center rounded-sm border border-[#14352B] px-4 text-xs font-semibold text-[#14352B] transition-colors group-hover:bg-[#14352B] group-hover:text-[#F7F4EE]">
                          View details
                        </span>
                      </div>
                    </Link>
                  </li>
                ))}
              </ul>

              {totalPages > 1 && (
                <nav
                  aria-label="Pagination"
                  className="mt-8 flex items-center justify-between gap-4"
                >
                  <button
                    type="button"
                    disabled={page <= 1}
                    onClick={() => setPage((p) => Math.max(1, p - 1))}
                    className="inline-flex min-h-11 items-center rounded-sm border border-[#C7CDC5] bg-white px-5 text-sm font-medium text-[#14352B] transition-colors hover:border-[#14352B] disabled:cursor-not-allowed disabled:opacity-40"
                  >
                    Previous
                  </button>
                  <span className="text-sm text-[#4F5A55]">
                    Page {data.page} of {totalPages}
                  </span>
                  <button
                    type="button"
                    disabled={page >= totalPages}
                    onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
                    className="inline-flex min-h-11 items-center rounded-sm border border-[#C7CDC5] bg-white px-5 text-sm font-medium text-[#14352B] transition-colors hover:border-[#14352B] disabled:cursor-not-allowed disabled:opacity-40"
                  >
                    Next
                  </button>
                </nav>
              )}
            </>
          )
        )}
      </div>
    </WorkerLayout>
  )
}
