import {
  ClipboardCheck,
  ClipboardList,
  FileText,
  LayoutDashboard,
  ListChecks,
  MessageSquareText,
  ScanText,
} from 'lucide-react'
import { Link, NavLink } from 'react-router-dom'

export const appNavigation = [
  { to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/analyze', label: 'Analyse Request', icon: ScanText },
  { to: '/results', label: 'Analysis Results', icon: ClipboardCheck },
  { to: '/brief', label: 'Project Brief', icon: FileText },
  { to: '/deliverables', label: 'Deliverables', icon: ListChecks },
  { to: '/questions', label: 'Client Questions', icon: MessageSquareText },
]

type AppSidebarProps = {
  onNavigate?: () => void
}

export default function AppSidebar({ onNavigate }: AppSidebarProps) {
  return (
    <div className="flex h-full flex-col">
      <div className="border-b-2 border-ink px-5 py-5">
        <Link
          to="/dashboard"
          onClick={onNavigate}
          className="inline-flex items-center gap-2 text-lg font-black"
        >
          <span className="grid h-9 w-9 place-items-center border-2 border-ink bg-yellow">
            <ClipboardList size={20} aria-hidden="true" />
          </span>
          BriefReady
        </Link>
        <p className="ml-11 mt-1 text-[11px] font-bold uppercase tracking-[0.15em] text-ink/50">
          Project workspace
        </p>
      </div>
      <nav aria-label="Workspace navigation" className="flex-1 space-y-1 px-3 py-5">
        <p className="mb-3 px-3 text-[11px] font-extrabold uppercase tracking-[0.18em] text-ink/50">
          Workspace
        </p>
        {appNavigation.map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            onClick={onNavigate}
            className={({ isActive }) =>
              `flex min-h-11 items-center gap-3 border-2 px-3 py-2.5 text-sm font-bold transition-colors ${
                isActive
                  ? 'border-ink bg-yellow shadow-[2px_2px_0_0_#202020]'
                  : 'border-transparent hover:border-ink/25 hover:bg-white/70'
              }`
            }
          >
            <Icon size={18} aria-hidden="true" />
            {label}
          </NavLink>
        ))}
      </nav>
      <div className="border-t-2 border-ink/15 p-4">
        <Link
          to="/"
          className="block px-3 py-2 text-sm font-bold text-ink/65 underline-offset-4 hover:text-ink hover:underline"
        >
          ← Back to BriefReady home
        </Link>
        <p className="mt-3 px-3 text-xs leading-5 text-ink/50">
          No project history is saved. Submitted requests are sent to the configured backend.
        </p>
      </div>
    </div>
  )
}
