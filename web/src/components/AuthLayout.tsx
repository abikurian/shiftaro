import type { ReactNode } from 'react'
import { Link } from 'react-router-dom'

interface AuthLayoutProps {
  title: string
  description: string
  children: ReactNode
}

export function AuthLayout({ title, description, children }: AuthLayoutProps) {
  return (
    <main className="grid min-h-dvh bg-[#F7F4EE] text-[#14352B] lg:grid-cols-[45%_55%]">
      <div className="flex min-w-0 items-center justify-center px-6 py-7 sm:px-10 xl:px-14">
        <div className="w-full max-w-[26rem]">
          <Link to="/" className="flex h-11 w-40 items-center overflow-hidden">
            <img
              src="/images/shiftaro-logo.webp"
              className="-mx-[8.5%] w-[117%] max-w-none"
              alt="Shiftaro"
            />
          </Link>
          <h1 className="mt-7 text-[2rem] font-bold leading-tight tracking-[-0.035em] sm:mt-10 sm:text-[2.5rem]">
            {title}
          </h1>
          <p className="mt-2 leading-relaxed text-[#4F5A55]">{description}</p>
          <div className="mt-6">{children}</div>
        </div>
      </div>
      <div
        aria-hidden="true"
        className="hidden items-center justify-center bg-[#193E35] p-8 lg:flex xl:p-12"
      >
        <img
          src="/images/shiftaro-auth-illustration.svg"
          alt=""
          className="h-auto w-full max-h-[calc(100dvh-4rem)] max-w-[680px] object-contain"
        />
      </div>
    </main>
  )
}
