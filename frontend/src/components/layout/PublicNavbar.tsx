import { ArrowUpRight, ClipboardList } from 'lucide-react'
import { Link, NavLink } from 'react-router-dom'
import Button from '../common/Button'

const publicLinks = [
  { to: '/features', label: 'Features' },
  { to: '/how-it-works', label: 'How it works' },
]

export default function PublicNavbar() {
  return (
    <header className="border-b-2 border-ink bg-cream">
      <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-x-6 gap-y-4 px-5 py-4 sm:px-8">
        <Link to="/" className="inline-flex items-center gap-2 text-lg font-black tracking-tight">
          <span className="grid h-9 w-9 place-items-center border-2 border-ink bg-yellow">
            <ClipboardList size={20} aria-hidden="true" />
          </span>
          BriefReady
        </Link>
        <nav aria-label="Main navigation" className="order-3 flex w-full items-center gap-5 sm:order-none sm:w-auto">
          {publicLinks.map(({ to, label }) => (
            <NavLink
              key={to}
              to={to}
              className={({ isActive }) =>
                `text-sm font-bold underline-offset-4 hover:underline ${
                  isActive ? 'underline decoration-2' : ''
                }`
              }
            >
              {label}
            </NavLink>
          ))}
        </nav>
        <Button to="/dashboard" className="min-h-10 px-4 py-2">
          Open workspace
          <ArrowUpRight size={16} aria-hidden="true" />
        </Button>
      </div>
    </header>
  )
}
