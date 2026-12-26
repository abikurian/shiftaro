import type { ReactNode } from 'react'
import { Link } from 'react-router-dom'

interface AuthLayoutProps {
  eyebrow: string
  title: string
  description: string
  children: ReactNode
}

export function AuthLayout({
  eyebrow,
  title,
  description,
  children,
}: AuthLayoutProps) {
  return (
    <div className="min-h-screen bg-[#F6F3EE] lg:grid lg:grid-cols-[5fr_6fr]">
      <aside className="flex flex-col justify-between bg-[#1A1A18] px-6 py-6 text-[#F6F3EE] sm:px-10 lg:px-14 lg:py-12">
        <Link
          to="/login"
          className="inline-flex w-fit items-center gap-2.5 text-xl font-semibold tracking-tight text-[#F6F3EE]"
          style={{ fontFamily: 'var(--font-display)' }}
        >
          <span
            aria-hidden="true"
            className="inline-block h-3 w-3 bg-[#B44C2B]"
          />
          Shiftaro
        </Link>

        <div className="mt-10 hidden max-w-md lg:mt-0 lg:block">
          <p className="text-xs font-medium tracking-[0.14em] text-[#B44C2B] uppercase">
            Events &amp; Hospitality
          </p>
          <h2 className="mt-3 text-3xl font-semibold text-[#F6F3EE]">
            Reliable crews for local events, shifts, and venues.
          </h2>
          <p className="mt-4 text-sm leading-relaxed text-[#C7C1B7]">
            Built for staff looking for verified shifts and employers coordinating
            on-site hospitality teams.
          </p>
        </div>

        <p className="hidden text-xs text-[#918B80] lg:block">
          Shiftaro Workforce Portal
        </p>
      </aside>

      <main className="flex items-start justify-center px-6 py-10 sm:px-10 lg:items-center lg:px-16 lg:py-14">
        <div className="w-full max-w-md">
          <p className="text-xs font-medium tracking-[0.12em] text-[#5B5852] uppercase">
            {eyebrow}
          </p>
          <h1 className="mt-2 text-3xl font-semibold text-[#1A1A18]">
            {title}
          </h1>
          <p className="mt-2.5 text-sm leading-relaxed text-[#5B5852]">
            {description}
          </p>
          <div className="mt-8">{children}</div>
        </div>
      </main>
    </div>
  )
}
