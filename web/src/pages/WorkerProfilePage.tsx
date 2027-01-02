import {
  useCallback,
  useEffect,
  useMemo,
  useState,
  type FormEvent,
  type KeyboardEvent,
} from 'react'
import { Alert } from '../components/Alert'
import { WorkerLayout } from '../components/WorkerLayout'
import { useAuth } from '../hooks/useAuth'
import { fetchWorkerProfile, saveWorkerProfile } from '../services/api'
import { getFreshIdToken } from '../services/firebaseAuth'
import { ApiError } from '../types/auth'
import type { WorkerProfile, WorkerProfilePayload } from '../types/profile'

interface ProfileFormState {
  fullName: string
  phone: string
  district: string
  locality: string
  skills: string[]
  noExperience: boolean
  experienceMonths: string
  bio: string
}

const EMPTY_FORM: ProfileFormState = {
  fullName: '',
  phone: '',
  district: '',
  locality: '',
  skills: [],
  noExperience: true,
  experienceMonths: '0',
  bio: '',
}

function profileToForm(profile: WorkerProfile): ProfileFormState {
  return {
    fullName: profile.full_name,
    phone: profile.phone ?? '',
    district: profile.district,
    locality: profile.locality,
    skills: [...profile.skills],
    noExperience: profile.experience_months === 0,
    experienceMonths: String(profile.experience_months),
    bio: profile.bio ?? '',
  }
}

function normalizeSkill(raw: string): string {
  return raw.trim().toLowerCase().replace(/\s+/g, ' ')
}

function formSnapshot(form: ProfileFormState): string {
  return JSON.stringify({
    fullName: form.fullName.trim(),
    phone: form.phone.trim(),
    district: form.district.trim(),
    locality: form.locality.trim(),
    skills: form.skills,
    noExperience: form.noExperience,
    experienceMonths: form.noExperience ? '0' : form.experienceMonths.trim(),
    bio: form.bio.trim(),
  })
}

export function WorkerProfilePage() {
  const { firebaseUser, logout } = useAuth()
  const [form, setForm] = useState<ProfileFormState>(EMPTY_FORM)
  const [baseline, setBaseline] = useState<ProfileFormState>(EMPTY_FORM)
  const [hasProfile, setHasProfile] = useState(false)
  const [skillInput, setSkillInput] = useState('')
  const [skillError, setSkillError] = useState<string | null>(null)

  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [loadError, setLoadError] = useState<string | null>(null)
  const [saveError, setSaveError] = useState<string | null>(null)
  const [saveSuccess, setSaveSuccess] = useState<string | null>(null)
  const [sessionExpired, setSessionExpired] = useState(false)

  const isDirty = useMemo(
    () => formSnapshot(form) !== formSnapshot(baseline),
    [form, baseline],
  )

  useEffect(() => {
    if (!isDirty) return
    function handleBeforeUnload(event: BeforeUnloadEvent) {
      event.preventDefault()
      event.returnValue = ''
    }
    window.addEventListener('beforeunload', handleBeforeUnload)
    return () => window.removeEventListener('beforeunload', handleBeforeUnload)
  }, [isDirty])

  const loadProfile = useCallback(
    async (forceTokenRefresh = false) => {
      if (!firebaseUser) return
      setLoading(true)
      setLoadError(null)
      setSessionExpired(false)
      try {
        const token = await getFreshIdToken(firebaseUser, forceTokenRefresh)
        const profile = await fetchWorkerProfile(token)
        const nextForm = profileToForm(profile)
        setForm(nextForm)
        setBaseline(nextForm)
        setHasProfile(true)
      } catch (err) {
        if (err instanceof ApiError && err.status === 404) {
          setForm(EMPTY_FORM)
          setBaseline(EMPTY_FORM)
          setHasProfile(false)
        } else if (err instanceof ApiError && err.status === 401) {
          if (!forceTokenRefresh) {
            try {
              const refreshed = await getFreshIdToken(firebaseUser, true)
              const profile = await fetchWorkerProfile(refreshed)
              const nextForm = profileToForm(profile)
              setForm(nextForm)
              setBaseline(nextForm)
              setHasProfile(true)
              return
            } catch (retryErr) {
              if (retryErr instanceof ApiError && retryErr.status === 404) {
                setForm(EMPTY_FORM)
                setBaseline(EMPTY_FORM)
                setHasProfile(false)
                return
              }
              setSessionExpired(true)
              setLoadError('Your session has expired. Please sign in again.')
              return
            }
          }
          setSessionExpired(true)
          setLoadError('Your session has expired. Please sign in again.')
        } else if (err instanceof ApiError) {
          setLoadError(err.message)
        } else {
          setLoadError('Could not load your profile. Please try again.')
        }
      } finally {
        setLoading(false)
      }
    },
    [firebaseUser],
  )

  useEffect(() => {
    void loadProfile()
  }, [loadProfile])

  function handleAddSkill() {
    setSkillError(null)
    const cleaned = normalizeSkill(skillInput)
    if (!cleaned) return
    if (cleaned.length > 50) {
      setSkillError('Each skill must be 50 characters or fewer.')
      return
    }
    if (form.skills.includes(cleaned)) {
      setSkillError('That skill is already added.')
      return
    }
    if (form.skills.length >= 30) {
      setSkillError('You can add up to 30 skills.')
      return
    }
    setForm((prev) => ({ ...prev, skills: [...prev.skills, cleaned] }))
    setSkillInput('')
    setSaveSuccess(null)
  }

  function handleSkillKeyDown(event: KeyboardEvent<HTMLInputElement>) {
    if (event.key === 'Enter') {
      event.preventDefault()
      handleAddSkill()
    }
  }

  function handleRemoveSkill(skill: string) {
    setForm((prev) => ({
      ...prev,
      skills: prev.skills.filter((item) => item !== skill),
    }))
    setSaveSuccess(null)
  }

  function handleDiscard() {
    setForm(baseline)
    setSkillInput('')
    setSkillError(null)
    setSaveError(null)
    setSaveSuccess(null)
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!firebaseUser) return
    setSaveError(null)
    setSaveSuccess(null)
    setSkillError(null)

    const fullName = form.fullName.trim()
    const district = form.district.trim()
    const locality = form.locality.trim()
    const phone = form.phone.trim()
    const bio = form.bio.trim()

    if (!fullName) {
      setSaveError('Full name is required.')
      return
    }
    if (!district) {
      setSaveError('District is required.')
      return
    }
    if (!locality) {
      setSaveError('Locality is required.')
      return
    }
    if (phone.length > 20) {
      setSaveError('Phone number must be 20 characters or fewer.')
      return
    }
    if (bio.length > 1000) {
      setSaveError('Bio must be 1,000 characters or fewer.')
      return
    }

    let experienceMonths = 0
    if (!form.noExperience) {
      const parsed = Number(form.experienceMonths)
      if (!Number.isInteger(parsed) || parsed < 0 || parsed > 600) {
        setSaveError('Experience must be a whole number between 0 and 600 months.')
        return
      }
      experienceMonths = parsed
    }

    const payload: WorkerProfilePayload = {
      full_name: fullName,
      phone: phone ? phone : null,
      district,
      locality,
      skills: form.skills,
      experience_months: experienceMonths,
      bio: bio ? bio : null,
    }

    setSaving(true)
    try {
      const token = await getFreshIdToken(firebaseUser, false)
      const saved = await saveWorkerProfile(token, payload)
      const savedForm = profileToForm(saved)
      setForm(savedForm)
      setBaseline(savedForm)
      const wasCreate = !hasProfile
      setHasProfile(true)
      setSaveSuccess(
        wasCreate
          ? 'Your worker profile has been created.'
          : 'Your worker profile has been updated.',
      )
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        setSessionExpired(true)
        setSaveError('Your session has expired. Please sign in again.')
      } else if (err instanceof ApiError) {
        setSaveError(err.message)
      } else {
        setSaveError('Could not save your profile. Please try again.')
      }
    } finally {
      setSaving(false)
    }
  }

  const inputClass =
    'min-h-11 w-full rounded-sm border border-[#C7CDC5] bg-white px-3.5 text-sm text-[#1B2421] placeholder:text-[#68746E] focus:border-[#14352B] focus:outline-none focus:ring-1 focus:ring-[#14352B] disabled:cursor-not-allowed disabled:bg-[#EFEAE1]/60 disabled:text-[#68746E]'

  return (
    <WorkerLayout>
      <div className="max-w-2xl">
        <p className="text-xs font-semibold uppercase tracking-[0.08em] text-[#4F5A55]">
          {hasProfile ? 'Worker profile' : 'Profile setup'}
        </p>
        <h1 className="mt-1.5 text-3xl font-bold tracking-[-0.03em] text-[#14352B] sm:text-4xl">
          {hasProfile ? 'Edit your profile' : 'Create your worker profile'}
        </h1>
        <p className="mt-2.5 text-base leading-relaxed text-[#4F5A55]">
          Share your location, skills, and experience so employers can review
          your fit when you apply for shifts.
        </p>

        {loading ? (
          <div className="py-12" role="status">
            <p className="text-sm font-medium text-[#4F5A55]">
              Loading your profile...
            </p>
          </div>
        ) : loadError ? (
          <div className="mt-8 space-y-4">
            <Alert variant="error">{loadError}</Alert>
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
                onClick={() => void loadProfile()}
                className="inline-flex min-h-11 items-center rounded-sm border border-[#14352B] px-5 text-sm font-semibold text-[#14352B]"
              >
                Try again
              </button>
            )}
          </div>
        ) : (
          <form onSubmit={handleSubmit} className="mt-8 space-y-6" noValidate>
            {!hasProfile && (
              <Alert variant="info">
                No worker profile exists yet. Fill in the details below to
                create yours.
              </Alert>
            )}
            {saveError && <Alert variant="error">{saveError}</Alert>}
            {saveSuccess && <Alert variant="success">{saveSuccess}</Alert>}

            <div className="grid gap-5 border-t border-[#D8D2C6] pt-6 sm:grid-cols-2">
              <div className="sm:col-span-2">
                <label
                  htmlFor="profile-full-name"
                  className="mb-1.5 block text-sm font-medium text-[#14352B]"
                >
                  Full name
                </label>
                <input
                  id="profile-full-name"
                  type="text"
                  required
                  maxLength={120}
                  value={form.fullName}
                  onChange={(e) => {
                    setForm((prev) => ({ ...prev, fullName: e.target.value }))
                    setSaveSuccess(null)
                  }}
                  placeholder="Enter your full name"
                  className={inputClass}
                />
              </div>

              <div className="sm:col-span-2">
                <label
                  htmlFor="profile-phone"
                  className="mb-1.5 block text-sm font-medium text-[#14352B]"
                >
                  Phone number <span className="font-normal text-[#4F5A55]">(optional)</span>
                </label>
                <input
                  id="profile-phone"
                  type="tel"
                  maxLength={20}
                  value={form.phone}
                  onChange={(e) => {
                    setForm((prev) => ({ ...prev, phone: e.target.value }))
                    setSaveSuccess(null)
                  }}
                  placeholder="e.g. +91 9876543210"
                  className={inputClass}
                />
                <p className="mt-1 text-xs text-[#4F5A55]">
                  Your phone number is not shown in public applicant summaries.
                </p>
              </div>

              <div>
                <label
                  htmlFor="profile-district"
                  className="mb-1.5 block text-sm font-medium text-[#14352B]"
                >
                  District
                </label>
                <input
                  id="profile-district"
                  type="text"
                  required
                  maxLength={80}
                  value={form.district}
                  onChange={(e) => {
                    setForm((prev) => ({ ...prev, district: e.target.value }))
                    setSaveSuccess(null)
                  }}
                  placeholder="e.g. Ernakulam"
                  className={inputClass}
                />
              </div>

              <div>
                <label
                  htmlFor="profile-locality"
                  className="mb-1.5 block text-sm font-medium text-[#14352B]"
                >
                  Locality
                </label>
                <input
                  id="profile-locality"
                  type="text"
                  required
                  maxLength={120}
                  value={form.locality}
                  onChange={(e) => {
                    setForm((prev) => ({ ...prev, locality: e.target.value }))
                    setSaveSuccess(null)
                  }}
                  placeholder="e.g. Kakkanad"
                  className={inputClass}
                />
              </div>
            </div>

            <div className="border-t border-[#D8D2C6] pt-6">
              <label
                htmlFor="profile-skill-input"
                className="mb-1.5 block text-sm font-medium text-[#14352B]"
              >
                Skills <span className="font-normal text-[#4F5A55]">(up to 30)</span>
              </label>
              <div className="flex flex-col gap-2.5 sm:flex-row">
                <input
                  id="profile-skill-input"
                  type="text"
                  maxLength={50}
                  value={skillInput}
                  onChange={(e) => {
                    setSkillInput(e.target.value)
                    setSkillError(null)
                  }}
                  onKeyDown={handleSkillKeyDown}
                  placeholder="e.g. Catering, Stage setup, Photography"
                  className={inputClass}
                />
                <button
                  type="button"
                  onClick={handleAddSkill}
                  className="inline-flex min-h-11 shrink-0 items-center justify-center rounded-sm border border-[#14352B] bg-white px-5 text-sm font-semibold text-[#14352B] transition-colors hover:bg-[#EFEAE1]"
                >
                  Add skill
                </button>
              </div>
              {skillError && (
                <p className="mt-1.5 text-xs text-[#9F2D20]" role="alert">
                  {skillError}
                </p>
              )}

              {form.skills.length > 0 ? (
                <ul
                  aria-label="Added skills"
                  className="mt-3 flex flex-wrap gap-2"
                >
                  {form.skills.map((skill) => (
                    <li
                      key={skill}
                      className="inline-flex items-center gap-1.5 rounded-sm border border-[#D8D2C6] bg-[#EFEAE1]/70 pl-3 pr-1.5 py-1 text-sm font-medium capitalize text-[#1B2421]"
                    >
                      <span>{skill}</span>
                      <button
                        type="button"
                        onClick={() => handleRemoveSkill(skill)}
                        aria-label={`Remove ${skill}`}
                        className="inline-flex h-6 w-6 items-center justify-center rounded-sm text-[#4F5A55] transition-colors hover:bg-[#D8D2C6] hover:text-[#14352B]"
                      >
                        ×
                      </button>
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="mt-2 text-xs text-[#4F5A55]">
                  No skills added yet. Press Enter or click Add skill to include
                  one.
                </p>
              )}
            </div>

            <div className="border-t border-[#D8D2C6] pt-6">
              <p className="text-sm font-medium text-[#14352B]">
                Work experience
              </p>

              <label className="mt-3 flex min-h-11 cursor-pointer items-center gap-3 rounded-sm border border-[#D8D2C6] bg-white px-3.5 py-2.5 text-sm text-[#1B2421]">
                <input
                  type="checkbox"
                  checked={form.noExperience}
                  onChange={(e) => {
                    const checked = e.target.checked
                    setForm((prev) => ({
                      ...prev,
                      noExperience: checked,
                      experienceMonths: checked
                        ? '0'
                        : prev.experienceMonths === '0'
                          ? ''
                          : prev.experienceMonths,
                    }))
                    setSaveSuccess(null)
                  }}
                  className="h-4 w-4 accent-[#14352B]"
                />
                <span>No previous work experience (student or beginner)</span>
              </label>

              <div className="mt-4 max-w-xs">
                <label
                  htmlFor="profile-experience"
                  className="mb-1.5 block text-sm font-medium text-[#14352B]"
                >
                  Experience in months
                </label>
                <input
                  id="profile-experience"
                  type="number"
                  min={0}
                  max={600}
                  step={1}
                  disabled={form.noExperience}
                  value={form.noExperience ? '0' : form.experienceMonths}
                  onChange={(e) => {
                    setForm((prev) => ({
                      ...prev,
                      experienceMonths: e.target.value,
                    }))
                    setSaveSuccess(null)
                  }}
                  placeholder="e.g. 12"
                  className={inputClass}
                />
              </div>
            </div>

            <div className="border-t border-[#D8D2C6] pt-6">
              <div className="mb-1.5 flex items-baseline justify-between">
                <label
                  htmlFor="profile-bio"
                  className="text-sm font-medium text-[#14352B]"
                >
                  Short bio <span className="font-normal text-[#4F5A55]">(optional)</span>
                </label>
                <span className="text-xs text-[#4F5A55]">
                  {form.bio.length}/1000
                </span>
              </div>
              <textarea
                id="profile-bio"
                rows={4}
                maxLength={1000}
                value={form.bio}
                onChange={(e) => {
                  setForm((prev) => ({ ...prev, bio: e.target.value }))
                  setSaveSuccess(null)
                }}
                placeholder="Briefly describe the types of events or shifts you enjoy working."
                className="w-full rounded-sm border border-[#C7CDC5] bg-white px-3.5 py-2.5 text-sm leading-relaxed text-[#1B2421] placeholder:text-[#68746E] focus:border-[#14352B] focus:outline-none focus:ring-1 focus:ring-[#14352B]"
              />
            </div>

            <div className="flex flex-wrap items-center justify-between gap-4 border-t border-[#D8D2C6] pt-6">
              <p className="text-xs text-[#4F5A55]" role="status">
                {isDirty ? 'You have unsaved changes.' : 'All changes saved.'}
              </p>

              <div className="flex flex-wrap gap-3">
                {isDirty && (
                  <button
                    type="button"
                    onClick={handleDiscard}
                    disabled={saving}
                    className="inline-flex min-h-11 items-center rounded-sm border border-[#C7CDC5] bg-white px-5 text-sm font-medium text-[#14352B] transition-colors hover:border-[#14352B] disabled:opacity-50"
                  >
                    Discard changes
                  </button>
                )}
                <button
                  type="submit"
                  disabled={saving || (hasProfile && !isDirty)}
                  className="inline-flex min-h-11 items-center rounded-sm bg-[#14352B] px-6 text-sm font-semibold text-[#F7F4EE] transition-colors hover:bg-[#0E2720] disabled:cursor-not-allowed disabled:opacity-50"
                >
                  {saving
                    ? 'Saving...'
                    : hasProfile
                      ? 'Save changes'
                      : 'Create profile'}
                </button>
              </div>
            </div>
          </form>
        )}
      </div>
    </WorkerLayout>
  )
}
