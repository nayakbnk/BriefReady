import { ArrowLeft } from 'lucide-react'
import Button from '../components/common/Button'

export default function NotFoundPage() {
  return (
    <main className="grid min-h-screen place-items-center bg-cream px-5 py-12">
      <div className="max-w-lg border-2 border-ink bg-white p-7 shadow-[5px_5px_0_0_#202020] sm:p-10">
        <p className="text-sm font-black uppercase tracking-[0.16em] text-ink/50">404 · Page not found</p>
        <h1 className="mt-3 text-3xl font-black">That page isn’t in this brief.</h1>
        <p className="mt-3 leading-7 text-ink/70">Use the navigation to return to a BriefReady page.</p>
        <Button to="/" className="mt-6">
          <ArrowLeft size={17} aria-hidden="true" />
          Back to home
        </Button>
      </div>
    </main>
  )
}
