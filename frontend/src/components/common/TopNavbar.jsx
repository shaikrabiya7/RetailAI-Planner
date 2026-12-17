import { BellIcon, MenuIcon, PlusIcon, SearchIcon } from './Icons'

/**
 * Sticky top navigation bar with mobile drawer toggle, search, quick actions, and user session.
 */
export function TopNavbar({
  title,
  user,
  searchQuery,
  onSearchChange,
  onOpenMobileMenu,
  onNewPromotion,
  onLogout,
}) {
  return (
    <header className="sticky top-0 z-20 flex h-16 shrink-0 items-center justify-between gap-4 border-b border-slate-200 bg-white/95 px-4 backdrop-blur sm:px-6 lg:px-8">
      <div className="flex min-w-0 items-center gap-3">
        <button
          type="button"
          onClick={onOpenMobileMenu}
          className="inline-flex items-center justify-center rounded-lg border border-slate-200 bg-white p-2 text-slate-600 hover:bg-slate-50 hover:text-slate-900 lg:hidden"
          aria-label="Open navigation menu"
        >
          <MenuIcon className="h-5 w-5" />
        </button>

        <div className="min-w-0">
          <div className="flex items-center gap-2 text-xs text-slate-500">
            <span className="hidden sm:inline">RetailAI</span>
            <span className="hidden sm:inline">/</span>
            <span className="truncate font-medium text-slate-700">{title}</span>
          </div>
        </div>
      </div>

      <div className="flex flex-1 items-center justify-end gap-3 sm:gap-4">
        <div className="relative hidden w-full max-w-xs md:block lg:max-w-sm">
          <SearchIcon className="pointer-events-none absolute top-1/2 left-3 h-4 w-4 -translate-y-1/2 text-slate-400" />
          <input
            type="search"
            value={searchQuery}
            onChange={(e) => onSearchChange(e.target.value)}
            placeholder="Search campaigns, categories, SKUs..."
            aria-label="Search campaigns, categories, or SKUs"
            className="w-full rounded-lg border border-slate-200 bg-slate-50 py-2 pr-3 pl-9 text-sm text-slate-900 placeholder:text-slate-400 focus:border-indigo-500 focus:bg-white focus:ring-2 focus:ring-indigo-500/20 focus:outline-none"
          />
        </div>

        <button
          type="button"
          onClick={onNewPromotion}
          className="inline-flex items-center gap-1.5 rounded-lg bg-indigo-600 px-3.5 py-2 text-sm font-medium text-white shadow-xs transition-colors hover:bg-indigo-700 focus:ring-2 focus:ring-indigo-500/30 focus:outline-none"
        >
          <PlusIcon className="h-4 w-4" />
          <span className="hidden sm:inline">New Promotion</span>
        </button>

        <button
          type="button"
          className="relative rounded-lg border border-slate-200 bg-white p-2 text-slate-500 hover:bg-slate-50 hover:text-slate-800"
          aria-label="Notifications"
        >
          <BellIcon className="h-5 w-5" />
          <span className="absolute top-1.5 right-1.5 h-2 w-2 rounded-full bg-indigo-600 ring-2 ring-white" />
        </button>

        <div className="flex items-center gap-2.5 border-l border-slate-200 pl-3">
          <div className="flex h-8 w-8 items-center justify-center rounded-full bg-indigo-100 text-xs font-semibold text-indigo-700">
            {user?.initials ?? 'AS'}
          </div>
          <div className="hidden text-left xl:block">
            <p className="text-xs font-semibold text-slate-900">
              {user?.name ?? 'Alex Stone'}
            </p>
            <p className="text-[11px] text-slate-500">
              {user?.role ?? 'Category Lead'}
            </p>
          </div>
          <button
            type="button"
            onClick={onLogout}
            className="rounded-lg border border-slate-200 bg-white px-2.5 py-1.5 text-xs font-medium text-slate-600 transition-colors hover:bg-slate-50 hover:text-slate-900"
          >
            Sign out
          </button>
        </div>
      </div>
    </header>
  )
}
