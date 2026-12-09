import { ClipboardList } from 'lucide-react'
import { Link } from 'react-router-dom'

export default function PublicFooter() {
  return (
    <footer className="border-t-2 border-ink bg-ink text-white">
      <div className="mx-auto flex max-w-7xl flex-col gap-5 px-5 py-8 sm:flex-row sm:items-center sm:justify-between sm:px-8">
        <Link to="/" className="inline-flex items-center gap-2 font-extrabold">
          <ClipboardList size={19} aria-hidden="true" />
          BriefReady
        </Link>
        <p className="max-w-xl text-sm leading-6 text-white/70">
          Clearer requirements. More confident project conversations. Keep every brief grounded
          in the client’s own words.
        </p>
        <Link to="/how-it-works" className="text-sm font-bold underline underline-offset-4">
          How it works
        </Link>
      </div>
    </footer>
  )
}
