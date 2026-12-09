import { Menu, X } from 'lucide-react'
import { useEffect, useRef } from 'react'
import AppSidebar from './AppSidebar'

type MobileNavigationProps = {
  isOpen: boolean
  onToggle: () => void
  onClose: () => void
}

export default function MobileNavigation({
  isOpen,
  onToggle,
  onClose,
}: MobileNavigationProps) {
  const toggleButtonRef = useRef<HTMLButtonElement>(null)
  const panelRef = useRef<HTMLElement>(null)
  const onCloseRef = useRef(onClose)
  onCloseRef.current = onClose

  useEffect(() => {
    if (!isOpen) return
    const panel = panelRef.current
    if (!panel) return

    panel.focus()
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') {
        event.preventDefault()
        onCloseRef.current()
        return
      }
      if (event.key !== 'Tab') return

      const focusableElements = panel.querySelectorAll<HTMLElement>(
        'a[href], button:not([disabled]), input:not([disabled]), textarea:not([disabled]), select:not([disabled]), [tabindex]:not([tabindex="-1"])',
      )
      const first = focusableElements.item(0)
      const last = focusableElements.item(focusableElements.length - 1)

      if (!first || !last) {
        event.preventDefault()
        panel.focus()
      } else if (
        event.shiftKey &&
        (document.activeElement === first || document.activeElement === panel)
      ) {
        event.preventDefault()
        last.focus()
      } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault()
        first.focus()
      }
    }

    document.addEventListener('keydown', handleKeyDown)
    return () => {
      document.removeEventListener('keydown', handleKeyDown)
      toggleButtonRef.current?.focus()
    }
  }, [isOpen])

  return (
    <>
      <header
        aria-hidden={isOpen}
        className="sticky top-0 z-30 flex min-h-14 items-center justify-between border-b-2 border-ink bg-cream px-4 md:hidden"
      >
        <span className="font-black">BriefReady workspace</span>
        <button
          ref={toggleButtonRef}
          type="button"
          onClick={onToggle}
          aria-label={isOpen ? 'Close navigation menu' : 'Open navigation menu'}
          aria-expanded={isOpen}
          aria-controls="mobile-workspace-navigation"
          className="grid h-10 w-10 place-items-center border-2 border-ink bg-yellow"
        >
          {isOpen ? <X size={20} /> : <Menu size={20} />}
        </button>
      </header>
      {isOpen && (
        <div className="fixed inset-0 z-40 md:hidden">
          <button
            type="button"
            className="absolute inset-0 h-full w-full bg-ink/45"
            onClick={onClose}
            aria-label="Close navigation menu"
          />
          <aside
            ref={panelRef}
            id="mobile-workspace-navigation"
            role="dialog"
            aria-modal="true"
            aria-label="Workspace navigation"
            tabIndex={-1}
            className="absolute inset-y-0 left-0 w-[min(19rem,88vw)] border-r-2 border-ink bg-cream shadow-[5px_0_0_0_#202020]"
          >
            <button
              type="button"
              onClick={onClose}
              aria-label="Close workspace navigation"
              className="absolute right-3 top-3 z-10 grid h-9 w-9 place-items-center border-2 border-ink bg-yellow"
            >
              <X size={18} aria-hidden="true" />
            </button>
            <AppSidebar onNavigate={onClose} />
          </aside>
        </div>
      )}
    </>
  )
}
