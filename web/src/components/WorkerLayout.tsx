import { useState, type ReactNode } from 'react'
import { Link, NavLink, useNavigate } from 'react-router-dom'
import { useAuth } from '../hooks/useAuth'

interface WorkerLayoutProps {
  children: ReactNode
}

const navLinkClass = ({ isActive }: { isActive: boolean }) =>
  `inline-flex min-h-11 items-center text-sm font-medium transition-colors ${
    isActive
      ? 'text-[#14352B] underline decoration-[#14352B] decoration-2 underline-offset-8'
      : 'text-[#4F5A55] hover:text-[#14352B]'
  }`

export function WorkerLayout({ children }: WorkerLayoutProps) {
  const { logout } = useAuth()
  const navigate = useNavigate()
  const [menuOpen, setMenuOpen] = useState(false)
  const [signingOut, setSigningOut] = useState(false)

  async function handleLogout() {
    setSigningOut(true)
    try {
      await logout()
      navigate('/', { replace: true })
    } finally {
      setSigningOut(false)
    }
  }

  return (
    <div className="min-h-screen bg-[#F7F4EE] text-[#1B2421]">
      <header className="border-b border-[#D8D2C6] bg-[#F7F4EE]">
        <div className="mx-auto flex w-[calc(100%-2.5rem)] max-w-[1360px] items-center justify-between py-3 sm:w-[92%] md:py-4">
          <Link
            to="/worker/jobs"
            className="flex h-11 w-36 items-center overflow-hidden md:w-40"
          >
            <img
              src="/images/shiftaro-logo.webp"
              alt="Shiftaro"
              className="-mx-[8.5%] w-[117%] max-w-none mix-blend-multiply"
            />
          </Link>

          <nav aria-label="Worker navigation" className="hidden items-center gap-8 md:flex">
            <NavLink to="/worker/jobs" className={navLinkClass}>
              Open shifts
            </NavLink>
            <NavLink to="/worker/profile" className={navLinkClass}>
              Profile
            </NavLink>
            <NavLink to="/account" className={navLinkClass}>
              Account
            </NavLink>
            <button
              type="button"
              onClick={handleLogout}
              disabled={signingOut}
              className="inline-flex h-10 items-center rounded-sm border border-[#C7CDC5] bg-transparent px-4 text-sm font-medium text-[#14352B] transition-colors hover:border-[#14352B] disabled:opacity-50"
            >
              {signingOut ? 'Signing out...' : 'Sign out'}
            </button>
          </nav>

          <button
            type="button"
            aria-expanded={menuOpen}
            aria-controls="worker-mobile-menu"
            aria-label={menuOpen ? 'Close navigation menu' : 'Open navigation menu'}
            onClick={() => setMenuOpen((prev) => !prev)}
            className="inline-flex h-11 w-11 items-center justify-center text-[#14352B] md:hidden"
          >
            <svg
              className="h-5 w-5"
              viewBox="0 0 24 24"
              fill="none"
              stroke="currentColor"
              strokeWidth="2"
              aria-hidden="true"
            >
              {menuOpen ? (
                <path strokeLinecap="round" d="M6 6l12 12M18 6L6 18" />
              ) : (
                <path strokeLinecap="round" d="M4 7h16M4 12h16M4 17h16" />
              )}
            </svg>
          </button>
        </div>

        {menuOpen && (
          <nav
            id="worker-mobile-menu"
            aria-label="Mobile worker navigation"
            className="border-t border-[#D8D2C6] bg-[#F7F4EE] px-5 py-3 md:hidden"
          >
            <div className="flex flex-col gap-1">
              <NavLink
                to="/worker/jobs"
                onClick={() => setMenuOpen(false)}
                className="flex min-h-11 items-center text-sm font-medium text-[#14352B]"
              >
                Open shifts
              </NavLink>
              <NavLink
                to="/worker/profile"
                onClick={() => setMenuOpen(false)}
                className="flex min-h-11 items-center text-sm font-medium text-[#14352B]"
              >
                Profile
              </NavLink>
              <NavLink
                to="/account"
                onClick={() => setMenuOpen(false)}
                className="flex min-h-11 items-center text-sm font-medium text-[#14352B]"
              >
                Account
              </NavLink>
              <button
                type="button"
                onClick={handleLogout}
                disabled={signingOut}
                className="mt-2 inline-flex min-h-11 items-center justify-center rounded-sm border border-[#C7CDC5] px-4 text-sm font-medium text-[#14352B] disabled:opacity-50"
              >
                {signingOut ? 'Signing out...' : 'Sign out'}
              </button>
            </div>
          </nav>
        )}
      </header>

      <main className="mx-auto w-[calc(100%-2.5rem)] max-w-[1360px] py-8 sm:w-[92%] md:py-12">
        {children}
      </main>
    </div>
  )
}
