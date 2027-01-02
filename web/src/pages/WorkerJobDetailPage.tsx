import { useCallback, useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { Alert } from '../components/Alert'
import { WorkerLayout } from '../components/WorkerLayout'
import { useAuth } from '../hooks/useAuth'
import { fetchWorkerJobDetail } from '../services/api'
import { getFreshIdToken } from '../services/firebaseAuth'
import { ApiError } from '../types/auth'
import type { WorkerJob } from '../types/job'
import {
  formatCategoryLabel,
  formatCurrencyINR,
  formatExperience,
  formatShiftDateIST,
  formatShiftTimeRangeIST,
  formatVacancies,
} from '../utils/formatters'

export function WorkerJobDetailPage() {
  const { jobId } = useParams<{ jobId: string }>()
  const { firebaseUser, logout } = useAuth()
  const [job, setJob] = useState<WorkerJob | null>(null)
  const [loading, setLoading] = useState(true)
  const [notFound, setNotFound] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [sessionExpired, setSessionExpired] = useState(false)

  const loadDetail = useCallback(
    async (forceTokenRefresh = false) => {
      if (!firebaseUser || !jobId) return
      setLoading(true)
      setError(null)
      setNotFound(false)
      setSessionExpired(false)
      try {
        const token = await getFreshIdToken(firebaseUser, forceTokenRefresh)
        const result = await fetchWorkerJobDetail(token, jobId)
        setJob(result)
      } catch (err) {
        if (err instanceof ApiError && err.status === 404) {
          setNotFound(true)
        } else if (err instanceof ApiError && err.status === 401) {
          if (!forceTokenRefresh) {
            try {
              const refreshed = await getFreshIdToken(firebaseUser, true)
              const result = await fetchWorkerJobDetail(refreshed, jobId)
              setJob(result)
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
          setError('Could not load this shift. Please try again.')
        }
      } finally {
        setLoading(false)
      }
    },
    [firebaseUser, jobId],
  )

  useEffect(() => {
    void loadDetail()
  }, [loadDetail])

  return (
    <WorkerLayout>
      <Link
        to="/worker/jobs"
        className="inline-flex min-h-11 items-center text-sm font-medium text-[#14352B] underline underline-offset-4 hover:no-underline"
      >
        Back to open shifts
      </Link>

      {loading ? (
        <div className="py-12" role="status">
          <p className="text-sm font-medium text-[#4F5A55]">Loading shift details...</p>
        </div>
      ) : notFound ? (
        <div className="mt-6 max-w-lg border-t border-[#D8D2C6] pt-8">
          <h1 className="text-3xl font-bold text-[#14352B]">Shift unavailable</h1>
          <p className="mt-3 text-sm leading-relaxed text-[#4F5A55]">
            This shift could not be found, or it has already been filled, closed,
            cancelled, or started.
          </p>
          <Link
            to="/worker/jobs"
            className="mt-6 inline-flex min-h-11 items-center rounded-sm bg-[#14352B] px-5 text-sm font-semibold text-[#F7F4EE] hover:bg-[#0E2720]"
          >
            Browse open shifts
          </Link>
        </div>
      ) : error ? (
        <div className="mt-6 max-w-lg space-y-4">
          <Alert variant="error">{error}</Alert>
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
              onClick={() => void loadDetail()}
              className="inline-flex min-h-11 items-center rounded-sm border border-[#14352B] px-5 text-sm font-semibold text-[#14352B]"
            >
              Try again
            </button>
          )}
        </div>
      ) : (
        job && (
          <div className="mt-6 grid gap-10 lg:grid-cols-[7fr_4fr] lg:items-start lg:gap-14">
            <article className="min-w-0">
              <p className="text-xs font-semibold uppercase tracking-[0.08em] text-[#4F5A55]">
                {formatCategoryLabel(job.category)}
              </p>
              <h1 className="mt-2 text-3xl font-bold tracking-[-0.03em] text-[#14352B] sm:text-4xl lg:text-5xl">
                {job.title}
              </h1>
              <p className="mt-3 text-base font-medium text-[#1B2421]">
                {job.employer_business_name}
              </p>

              <section className="mt-8 border-t border-[#D8D2C6] pt-6">
                <h2 className="text-lg font-semibold text-[#14352B]">
                  Shift description
                </h2>
                <p className="mt-3 whitespace-pre-line text-base leading-relaxed text-[#4F5A55]">
                  {job.description}
                </p>
              </section>

              <section className="mt-8 border-t border-[#D8D2C6] pt-6">
                <h2 className="text-lg font-semibold text-[#14352B]">
                  Required skills
                </h2>
                {job.required_skills.length > 0 ? (
                  <ul className="mt-3 flex flex-wrap gap-2">
                    {job.required_skills.map((skill) => (
                      <li
                        key={skill}
                        className="rounded-sm border border-[#D8D2C6] bg-[#EFEAE1]/60 px-3 py-1 text-sm font-medium capitalize text-[#1B2421]"
                      >
                        {skill}
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="mt-2 text-sm text-[#4F5A55]">
                    No specific skills listed for this shift.
                  </p>
                )}
              </section>
            </article>

            <aside className="border border-[#D8D2C6] bg-[#EFEAE1]/40 p-6">
              <p className="text-3xl font-bold tabular-nums text-[#14352B]">
                {formatCurrencyINR(job.wage_per_shift)}
              </p>
              <p className="mt-0.5 text-sm text-[#4F5A55]">per shift</p>

              <dl className="mt-6 divide-y divide-[#D8D2C6] border-t border-[#D8D2C6] text-sm">
                <div className="py-3.5">
                  <dt className="text-xs font-semibold uppercase tracking-[0.06em] text-[#4F5A55]">
                    Date
                  </dt>
                  <dd className="mt-1 font-medium text-[#1B2421]">
                    {formatShiftDateIST(job.shift_start)}
                  </dd>
                </div>

                <div className="py-3.5">
                  <dt className="text-xs font-semibold uppercase tracking-[0.06em] text-[#4F5A55]">
                    Time (IST)
                  </dt>
                  <dd className="mt-1 font-medium text-[#1B2421]">
                    {formatShiftTimeRangeIST(job.shift_start, job.shift_end)}
                  </dd>
                </div>

                <div className="py-3.5">
                  <dt className="text-xs font-semibold uppercase tracking-[0.06em] text-[#4F5A55]">
                    Location
                  </dt>
                  <dd className="mt-1 font-medium text-[#1B2421]">
                    {job.venue ? `${job.venue}, ` : ''}
                    {job.locality}, {job.district}
                  </dd>
                </div>

                <div className="py-3.5">
                  <dt className="text-xs font-semibold uppercase tracking-[0.06em] text-[#4F5A55]">
                    Vacancies
                  </dt>
                  <dd className="mt-1 font-medium text-[#14352B]">
                    {formatVacancies(job.vacancies)}
                  </dd>
                </div>

                <div className="py-3.5">
                  <dt className="text-xs font-semibold uppercase tracking-[0.06em] text-[#4F5A55]">
                    Experience
                  </dt>
                  <dd className="mt-1 font-medium text-[#1B2421]">
                    {formatExperience(job.minimum_experience_months)}
                  </dd>
                </div>
              </dl>

              <p className="mt-6 border-t border-[#D8D2C6] pt-4 text-xs leading-relaxed text-[#4F5A55]">
                In-app shift applications are coming soon.
              </p>
            </aside>
          </div>
        )
      )}
    </WorkerLayout>
  )
}
