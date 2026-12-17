import { CloseIcon, SparklesIcon } from './Icons'
import { NAV_ITEMS } from '../../utils/navigation'

function NavButton({ item, isActive, onSelect }) {
  const Icon = item.icon
  return (
    <button
      type="button"
      onClick={() => onSelect(item.id)}
      aria-current={isActive ? 'page' : undefined}
      className={`group flex w-full items-center justify-between gap-2 rounded-lg px-3 py-2 text-left text-[13px] font-medium transition-colors ${
        isActive
          ? 'bg-indigo-50 text-indigo-700'
          : 'text-slate-600 hover:bg-slate-100 hover:text-slate-900'
      }`}
    >
      <span className="flex min-w-0 items-center gap-2.5">
        <Icon
          className={`h-4 w-4 shrink-0 transition-colors ${
            isActive
              ? 'text-indigo-600'
              : 'text-slate-400 group-hover:text-slate-600'
          }`}
        />
        <span className="truncate">{item.label}</span>
      </span>
      {item.badge && (
        <span className="shrink-0 rounded-full bg-indigo-100 px-2 py-0.5 text-[10px] font-semibold text-indigo-700">
          {item.badge}
        </span>
      )}
    </button>
  )
}

function SidebarContent({ activeNav, onSelectNav, apiHealth, onClose }) {
  const handleSelect = (id) => {
    onSelectNav(id)
    if (onClose) onClose()
  }

  const isConnected = apiHealth?.status === 'connected'

  return (
    <div className="flex h-full flex-col bg-white">
      <div className="flex h-16 shrink-0 items-center justify-between border-b border-slate-200 px-5">
        <div className="flex items-center gap-2.5">
          <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-indigo-600 text-white shadow-xs">
            <SparklesIcon className="h-5 w-5" />
          </div>
          <div>
            <p className="text-sm font-bold tracking-tight text-slate-900">
              RetailAI
            </p>
            <p className="text-[11px] font-medium text-slate-500">
              Promotion Planner
            </p>
          </div>
        </div>
        {onClose && (
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-700 lg:hidden"
            aria-label="Close navigation menu"
          >
            <CloseIcon className="h-5 w-5" />
          </button>
        )}
      </div>

      <nav aria-label="Primary" className="flex-1 overflow-y-auto px-3 py-4">
        <p className="mb-2 px-3 text-[11px] font-semibold tracking-wider text-slate-400 uppercase">
          Navigation
        </p>
        <div className="space-y-1">
          {NAV_ITEMS.map((item) => (
            <NavButton
              key={item.id}
              item={item}
              isActive={activeNav === item.id}
              onSelect={handleSelect}
            />
          ))}
        </div>
      </nav>

      <div className="shrink-0 border-t border-slate-200 p-4">
        <div className="rounded-xl border border-slate-200 bg-slate-50 p-3.5">
          <div className="flex items-center justify-between">
            <span className="text-xs font-semibold text-slate-800">
              {apiHealth?.cycle ?? 'Q4 Holiday Cycle'}
            </span>
            <span
              className={`inline-flex items-center gap-1.5 text-[11px] font-medium ${
                isConnected ? 'text-emerald-700' : 'text-amber-700'
              }`}
            >
              <span
                className={`h-1.5 w-1.5 rounded-full ${
                  isConnected ? 'bg-emerald-500' : 'bg-amber-500'
                }`}
              />
              {isConnected ? 'API Connected' : 'Connecting'}
            </span>
          </div>
          <p className="mt-1 text-xs text-slate-500">
            {apiHealth?.stores ?? 248} stores • Grocery &amp; CPG
          </p>
        </div>
      </div>
    </div>
  )
}

/**
 * Responsive sidebar navigation: fixed rail on desktop and slide-over drawer on mobile.
 */
export function Sidebar({
  activeNav,
  onSelectNav,
  apiHealth,
  mobileOpen,
  onCloseMobile,
}) {
  return (
    <>
      <aside className="hidden lg:fixed lg:inset-y-0 lg:left-0 lg:z-30 lg:flex lg:w-64 lg:flex-col lg:border-r lg:border-slate-200">
        <SidebarContent
          activeNav={activeNav}
          onSelectNav={onSelectNav}
          apiHealth={apiHealth}
        />
      </aside>

      {mobileOpen && (
        <div
          className="fixed inset-0 z-50 flex lg:hidden"
          role="dialog"
          aria-modal="true"
          aria-label="Mobile navigation"
        >
          <div
            className="fixed inset-0 bg-slate-900/40 backdrop-blur-[1px]"
            onClick={onCloseMobile}
          />
          <aside className="relative z-10 flex w-72 max-w-[80vw] flex-col border-r border-slate-200 bg-white shadow-xl">
            <SidebarContent
              activeNav={activeNav}
              onSelectNav={onSelectNav}
              apiHealth={apiHealth}
              onClose={onCloseMobile}
            />
          </aside>
        </div>
      )}
    </>
  )
}
