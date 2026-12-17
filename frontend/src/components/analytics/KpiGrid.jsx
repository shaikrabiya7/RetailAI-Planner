import { ArrowUpRightIcon } from '../common/Icons'

/**
 * Responsive 5-column KPI summary cards driven by backend dashboard data.
 */
export function KpiGrid({ metrics = [] }) {
  return (
    <section
      aria-label="Key performance indicators"
      className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-5"
    >
      {metrics.map((metric) => (
        <article
          key={metric.id}
          className="rounded-xl border border-slate-200/90 bg-white p-5 shadow-xs transition-shadow hover:shadow-sm"
        >
          <div className="flex flex-wrap items-start justify-between gap-2">
            <p className="text-sm font-medium text-slate-500">{metric.label}</p>
            <span
              className={`inline-flex shrink-0 items-center gap-0.5 rounded-full px-2 py-0.5 text-xs font-medium ${
                metric.positive
                  ? 'bg-emerald-50 text-emerald-700'
                  : 'bg-amber-50 text-amber-700'
              }`}
            >
              {metric.positive && <ArrowUpRightIcon className="h-3 w-3" />}
              {metric.delta}
            </span>
          </div>
          <p className="mt-3 text-2xl font-bold tracking-tight text-slate-900">
            {metric.value}
          </p>
          <p className="mt-1.5 text-xs text-slate-500">{metric.detail}</p>
        </article>
      ))}
    </section>
  )
}
