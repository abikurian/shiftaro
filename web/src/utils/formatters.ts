import { JOB_CATEGORIES, type JobCategory } from '../types/job'

const IST_TIMEZONE = 'Asia/Kolkata'

const categoryMap = new Map<JobCategory, string>(
  JOB_CATEGORIES.map((item) => [item.value, item.label]),
)

export function formatCategoryLabel(category: JobCategory): string {
  return categoryMap.get(category) ?? category
}

export function formatCurrencyINR(value: string | number): string {
  const num = typeof value === 'number' ? value : Number(value)
  if (!Number.isFinite(num)) return `₹${value}`
  const hasDecimals = Math.abs(num % 1) > 0.001
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    minimumFractionDigits: hasDecimals ? 2 : 0,
    maximumFractionDigits: hasDecimals ? 2 : 0,
  }).format(num)
}

export function formatShiftDateIST(iso: string): string {
  const date = new Date(iso)
  if (Number.isNaN(date.getTime())) return iso
  return new Intl.DateTimeFormat('en-IN', {
    timeZone: IST_TIMEZONE,
    weekday: 'short',
    day: 'numeric',
    month: 'short',
    year: 'numeric',
  }).format(date)
}

export function formatShiftTimeRangeIST(startIso: string, endIso: string): string {
  const start = new Date(startIso)
  const end = new Date(endIso)
  if (Number.isNaN(start.getTime()) || Number.isNaN(end.getTime())) {
    return ''
  }
  const timeFmt = new Intl.DateTimeFormat('en-IN', {
    timeZone: IST_TIMEZONE,
    hour: 'numeric',
    minute: '2-digit',
    hour12: true,
  })
  const startDate = formatShiftDateIST(startIso)
  const endDate = formatShiftDateIST(endIso)
  if (startDate !== endDate) {
    return `${timeFmt.format(start)} – ${endDate}, ${timeFmt.format(end)} IST`
  }
  return `${timeFmt.format(start)} – ${timeFmt.format(end)} IST`
}

export function formatExperience(months: number): string {
  if (months <= 0) return 'No minimum experience'
  if (months === 1) return '1 month experience'
  if (months % 12 === 0) {
    const years = months / 12
    return years === 1 ? '1 year experience' : `${years} years experience`
  }
  return `${months} months experience`
}

export function formatVacancies(count: number): string {
  return count === 1 ? '1 vacancy' : `${count} vacancies`
}
