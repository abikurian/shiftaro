import { useState } from 'react'
import { Link } from 'react-router-dom'

const categories = [
  {
    name: 'Catering',
    detail: 'Banquet servers, cooks and bar staff',
  },
  {
    name: 'Photography',
    detail: 'Wedding and event photographers',
  },
  {
    name: 'Videography',
    detail: 'Camera operators, editors and live crews',
  },
  {
    name: 'Event management',
    detail: 'Coordinators and stage managers',
  },
  {
    name: 'Hospitality',
    detail: 'Hosts, ushers and guest relations staff',
  },
  {
    name: 'Decoration',
    detail: 'Florists, lighting crews and set builders',
  },
  {
    name: 'Other',
    detail: 'Drivers, runners and logistics assistants',
  },
] as const

const workerSteps = [
  {
    step: '01',
    title: 'Create your profile',
    detail: 'Add your skills, experience and location.',
  },
  {
    step: '02',
    title: 'Browse open shifts',
    detail: 'Compare pay, hours and locations.',
  },
  {
    step: '03',
    title: 'Apply for a shift',
    detail: 'Send a message and track your application.',
  },
] as const

const employerSteps = [
  {
    step: '01',
    title: 'Introduce your business',
    detail: 'Add your business name and location.',
  },
  {
    step: '02',
    title: 'Post a shift',
    detail: 'List the hours, pay, skills and crew size.',
  },
  {
    step: '03',
    title: 'Confirm your crew',
    detail: 'Review applications and choose your team.',
  },
] as const

const container = 'mx-auto w-[calc(100%-2.5rem)] max-w-[1480px] sm:w-[90%]'

export function LandingPage() {
  const [menuOpen, setMenuOpen] = useState(false)

  return (
    <div className="min-h-screen bg-[#F7F4EE] text-[#1B2421]">
      <div className="flex min-h-[100svh] flex-col">
        <header className="shrink-0 border-b border-[#D8D2C6] bg-[#F7F4EE]">
        <div className={`${container} flex items-center justify-between py-3 md:py-4`}>
          <Link to="/" className="flex h-11 w-36 items-center overflow-hidden md:w-44">
            <img
              src="/images/shiftaro-logo.webp"
              alt="Shiftaro"
              className="-mx-[8.5%] w-[117%] max-w-none mix-blend-multiply"
            />
          </Link>

          <nav
            aria-label="Primary"
            className="hidden items-center gap-7 md:flex lg:gap-10 [&>a]:inline-flex [&>a]:min-h-11 [&>a]:items-center"
          >
            <a
              href="#categories"
              className="text-sm font-medium text-[#4F5A55] transition-colors hover:text-[#14352B]"
            >
              Categories
            </a>
            <a
              href="#how-it-works"
              className="text-sm font-medium text-[#4F5A55] transition-colors hover:text-[#14352B]"
            >
              How it works
            </a>
            <Link
              to="/login"
              className="text-sm font-medium text-[#1B2421] transition-colors hover:text-[#14352B]"
            >
              Sign in
            </Link>
            <Link
              to="/register"
              className="inline-flex h-11 items-center rounded-sm bg-[#14352B] px-5 text-sm font-semibold text-[#F7F4EE] transition-colors hover:bg-[#0E2720]"
            >
              Create account
            </Link>
          </nav>

          <button
            type="button"
            aria-expanded={menuOpen}
            aria-controls="mobile-menu"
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
            id="mobile-menu"
            aria-label="Mobile"
            className="border-t border-[#D8D2C6] bg-[#F7F4EE] px-5 py-4 sm:px-[5%] md:hidden"
          >
            <div className="flex flex-col gap-1">
              <a
                href="#categories"
                onClick={() => setMenuOpen(false)}
                className="flex min-h-11 items-center text-sm font-medium text-[#1B2421]"
              >
                Categories
              </a>
              <a
                href="#how-it-works"
                onClick={() => setMenuOpen(false)}
                className="flex min-h-11 items-center text-sm font-medium text-[#1B2421]"
              >
                How it works
              </a>
              <Link
                to="/login"
                onClick={() => setMenuOpen(false)}
                className="flex min-h-11 items-center text-sm font-medium text-[#1B2421]"
              >
                Sign in
              </Link>
              <Link
                to="/register"
                onClick={() => setMenuOpen(false)}
                className="mt-2 inline-flex h-11 items-center justify-center rounded-sm bg-[#14352B] px-5 text-sm font-semibold text-[#F7F4EE]"
              >
                Create account
              </Link>
            </div>
          </nav>
        )}
      </header>

        <section
          id="hero"
          className="flex flex-1 items-center py-8 md:py-[clamp(2rem,3vw,3rem)]"
        >
          <div className={`${container} grid items-center gap-7 md:grid-cols-[5fr_7fr] md:gap-x-[4%]`}>
            <div className="min-w-0">
              <h1 className="text-[clamp(2.6rem,12vw,4rem)] font-bold leading-[1.02] tracking-[-0.045em] text-[#14352B] md:text-[clamp(2.6rem,5.55vw,5.75rem)]">
                Good people.
                <br />
                Great shifts.
              </h1>
              <p className="mt-4 text-pretty max-w-[38ch] text-base leading-relaxed text-[#4F5A55] lg:mt-5 lg:text-lg xl:text-xl">
                Find local event and hospitality shifts, or hire a crew for your next event.
              </p>

              <div className="mt-6 flex flex-wrap gap-3 lg:mt-8">
                <Link
                  to="/login?role=worker"
                  className="inline-flex min-h-12 items-center justify-center rounded-sm bg-[#14352B] px-5 text-sm lg:px-7 lg:text-base font-semibold text-[#F7F4EE] transition-colors hover:bg-[#0E2720]"
                >
                  Find work
                </Link>
                <Link
                  to="/login?role=employer"
                  className="inline-flex min-h-12 items-center justify-center rounded-sm border border-[#14352B] bg-transparent px-5 text-sm lg:px-7 lg:text-base font-semibold text-[#14352B] transition-colors hover:bg-[#EFEAE1]"
                >
                  Hire workers
                </Link>
              </div>
            </div>

            <div className="bg-[#EFEAE1]">
              <img
                src="/images/shiftaro-hero.webp"
                srcSet="/images/shiftaro-hero-720.webp 720w, /images/shiftaro-hero.webp 1536w"
                sizes="(min-width: 768px) min(50.4vw, 829px), 95vw"
                width="1536"
                height="1024"
                fetchPriority="high"
                alt="Hospitality server, event coordinator, and wedding photographer standing together at an event venue"
                className="aspect-[3/2] w-full object-cover md:aspect-[4/3] lg:aspect-[3/2]"
              />
            </div>
          </div>
        </section>
      </div>

      <main>
        <section
          id="categories"
          className="bg-[#EFEAE1]/60 py-8 lg:py-10 xl:py-12"
        >
          <div className={container}>
            <h2 className="text-3xl font-bold text-[#14352B] lg:text-[clamp(2rem,3vw,3rem)]">
              Job categories
            </h2>
            <ul className="mt-5 grid gap-x-[6%] md:grid-cols-2">
              {categories.map((category) => (
                <li
                  key={category.name}
                  className="grid content-start gap-1 border-t border-[#D8D2C6] py-3 sm:grid-cols-[10rem_1fr] sm:items-baseline md:grid-cols-1 xl:grid-cols-[12rem_1fr]"
                >
                  <span className="text-base font-semibold text-[#14352B] xl:text-lg">
                    {category.name}
                  </span>
                  <span className="text-sm leading-relaxed text-[#4F5A55] sm:text-base">
                    {category.detail}
                  </span>
                </li>
              ))}
            </ul>
          </div>
        </section>

        <section
          id="how-it-works"
          className="py-8 lg:py-10 xl:py-12"
        >
          <div className={container}>
            <h2 className="text-3xl font-bold text-[#14352B] lg:text-[clamp(2rem,3vw,3rem)]">
              How Shiftaro works
            </h2>
            <div className="mt-5 grid gap-5 md:grid-cols-2 md:gap-x-[6%]">
              <div>
                <h3 className="border-b border-[#14352B] pb-3 text-xl font-semibold text-[#14352B]">
                  For workers
                </h3>
                <ol className="mt-4 space-y-3">
                  {workerSteps.map((item) => (
                    <li key={item.step} className="grid grid-cols-[1.5rem_1fr] gap-3">
                      <span className="pt-0.5 text-sm font-bold text-[#14352B]">
                        {item.step}
                      </span>
                      <div>
                        <p className="text-base font-semibold text-[#1B2421]">
                          {item.title}
                        </p>
                        <p className="mt-1 text-sm lg:text-base leading-relaxed text-[#4F5A55]">
                          {item.detail}
                        </p>
                      </div>
                    </li>
                  ))}
                </ol>
                <Link
                  to="/register?role=worker"
                  className="mt-2 inline-flex min-h-11 items-center text-sm font-semibold text-[#14352B] underline underline-offset-4 hover:text-[#0E2720]"
                >
                  Create a worker account
                </Link>
              </div>

              <div>
                <h3 className="border-b border-[#14352B] pb-3 text-xl font-semibold text-[#14352B]">
                  For employers
                </h3>
                <ol className="mt-4 space-y-3">
                  {employerSteps.map((item) => (
                    <li key={item.step} className="grid grid-cols-[1.5rem_1fr] gap-3">
                      <span className="pt-0.5 text-sm font-bold text-[#14352B]">
                        {item.step}
                      </span>
                      <div>
                        <p className="text-base font-semibold text-[#1B2421]">
                          {item.title}
                        </p>
                        <p className="mt-1 text-sm lg:text-base leading-relaxed text-[#4F5A55]">
                          {item.detail}
                        </p>
                      </div>
                    </li>
                  ))}
                </ol>
                <Link
                  to="/register?role=employer"
                  className="mt-2 inline-flex min-h-11 items-center text-sm font-semibold text-[#14352B] underline underline-offset-4 hover:text-[#0E2720]"
                >
                  Create an employer account
                </Link>
              </div>
            </div>
          </div>
        </section>
      </main>

      <footer className="border-t border-[#D8D2C6] bg-[#EFEAE1]/50">
        <div className={`${container} flex flex-col gap-2 py-5 sm:flex-row sm:items-center sm:justify-between`}>
          <div className="flex h-11 w-36 items-center overflow-hidden">
            <img
              src="/images/shiftaro-logo.webp"
              alt="Shiftaro"
              className="-mx-[8.5%] w-[117%] max-w-none mix-blend-multiply"
            />
          </div>
          <div className="flex flex-wrap items-center gap-6 text-sm font-medium text-[#1B2421]">
            <Link to="/login" className="min-h-11 inline-flex items-center hover:text-[#14352B]">
              Sign in
            </Link>
            <Link to="/register" className="min-h-11 inline-flex items-center hover:text-[#14352B]">
              Create account
            </Link>
          </div>
        </div>
      </footer>
    </div>
  )
}
