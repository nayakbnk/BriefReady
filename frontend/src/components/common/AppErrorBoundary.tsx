import { Component, type ReactNode } from 'react'

type AppErrorBoundaryProps = {
  children: ReactNode
}

type AppErrorBoundaryState = {
  hasError: boolean
}

export default class AppErrorBoundary extends Component<
  AppErrorBoundaryProps,
  AppErrorBoundaryState
> {
  state: AppErrorBoundaryState = { hasError: false }

  static getDerivedStateFromError(): AppErrorBoundaryState {
    return { hasError: true }
  }

  render() {
    if (!this.state.hasError) {
      return this.props.children
    }

    return (
      <main className="grid min-h-screen place-items-center bg-cream px-5 py-12">
        <section
          className="max-w-lg border-2 border-ink bg-white p-7 shadow-[5px_5px_0_0_#202020] sm:p-10"
          role="alert"
        >
          <h1 className="text-2xl font-black">BriefReady could not display this page.</h1>
          <p className="mt-3 text-sm leading-6 text-ink/70">
            Reload the application to try again. Reloading may clear work held only in this
            in-memory session.
          </p>
          <button
            type="button"
            className="mt-6 min-h-11 border-2 border-ink bg-yellow px-5 py-2.5 text-sm font-bold shadow-[3px_3px_0_0_#202020] focus-visible:outline"
            onClick={() => window.location.reload()}
          >
            Reload BriefReady
          </button>
        </section>
      </main>
    )
  }
}
