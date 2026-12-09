import { useState } from 'react'
import { Outlet } from 'react-router-dom'
import AppSidebar from '../components/layout/AppSidebar'
import MobileNavigation from '../components/layout/MobileNavigation'

export default function AppLayout() {
  const [isMobileNavigationOpen, setIsMobileNavigationOpen] = useState(false)

  return (
    <div className="min-h-screen bg-cream md:flex">
      <aside
        aria-hidden={isMobileNavigationOpen}
        className="hidden w-64 shrink-0 border-r-2 border-ink bg-cream md:fixed md:inset-y-0 md:flex"
      >
        <AppSidebar />
      </aside>
      <div className="min-h-screen min-w-0 flex-1 md:ml-64">
        <MobileNavigation
          isOpen={isMobileNavigationOpen}
          onToggle={() => setIsMobileNavigationOpen((isOpen) => !isOpen)}
          onClose={() => setIsMobileNavigationOpen(false)}
        />
        <main
          aria-hidden={isMobileNavigationOpen}
          className="mx-auto w-full max-w-6xl px-5 py-7 sm:px-8 sm:py-10"
        >
          <Outlet />
        </main>
      </div>
    </div>
  )
}
