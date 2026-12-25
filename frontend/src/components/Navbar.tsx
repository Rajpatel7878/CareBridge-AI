import { HeartPulse } from 'lucide-react'

function Navbar() {
  return (
    <header className="border-b border-slate-200 bg-white">
      <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-4 sm:px-6">
        <div className="flex items-center gap-2">
          <HeartPulse className="h-6 w-6 text-teal-600" aria-hidden="true" />
          <span className="text-lg font-semibold text-slate-900">CareBridge AI</span>
        </div>
        <nav className="hidden items-center gap-6 text-sm font-medium text-slate-600 sm:flex">
          <span className="cursor-default">Home</span>
          <span className="cursor-default">About</span>
          <span className="cursor-default">Contact</span>
        </nav>
      </div>
    </header>
  )
}

export default Navbar
