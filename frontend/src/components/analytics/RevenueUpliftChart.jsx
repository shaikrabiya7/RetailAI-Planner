import { useState } from 'react'

const MAX_TOTAL = 350

/**
 * Interactive weekly revenue chart comparing baseline demand against promo uplift.
 */
export function RevenueUpliftChart({ series = [] }) {
  const [windowSize, setWindowSize] = useState(8)
  const [selectedWeek, setSelectedWeek] = useState('W8')

  const visibleData = series.slice(-windowSize)
  const activePoint =
    visibleData.find((item) => item.week === selectedWeek) ??
    visibleData[visibleData.length - 1]

  if (!activePoint) {
    return (
      <section className="rounded-xl border border-slate-200/90 bg-white p-6 text-sm text-slate-500 shadow-xs">
        Loading forecast series...
      </section>
    )
  }

  const activeLiftPct = Math.round(
    (activePoint.uplift / activePoint.baseline) * 100,
  )

  return (
    <section className="rounded-xl border border-slate-200/90 bg-white p-5 shadow-xs sm:p-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div>
          <h2 className="text-base font-semibold text-slate-900">
            Weekly Revenue &amp; Promo Uplift
          </h2>
          <p className="mt-0.5 text-xs text-slate-500">
            Baseline forecast vs. incremental promotional revenue ($K)
          </p>
        </div>

        <div className="inline-flex self-start rounded-lg border border-slate-200 bg-slate-50 p-0.5">
          {[8, 12].map((size) => (
            <button
              key={size}
              type="button"
              onClick={() => setWindowSize(size)}
              className={`rounded-md px-3 py-1 text-xs font-medium transition-colors ${
                windowSize === size
                  ? 'bg-white text-slate-900 shadow-xs'
                  : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              {size} Weeks
            </button>
          ))}
        </div>
      </div>

      <div className="mt-4 flex flex-wrap items-center justify-between gap-3 rounded-lg border border-slate-100 bg-slate-50/80 px-3.5 py-2.5 text-xs">
        <div className="flex flex-wrap items-center gap-4">
          <span className="font-semibold text-slate-800">
            {activePoint.week} Summary
          </span>
          <span className="text-slate-600">
            Baseline:{' '}
            <strong className="text-slate-900">${activePoint.baseline}K</strong>
          </span>
          <span className="text-slate-600">
            Promo Uplift:{' '}
            <strong className="text-indigo-600">+${activePoint.uplift}K</strong>{' '}
            ({activeLiftPct}%)
          </span>
        </div>

        <div className="flex items-center gap-4">
          <span className="inline-flex items-center gap-1.5 text-slate-600">
            <span className="h-2.5 w-2.5 rounded-xs bg-slate-200" />
            Baseline
          </span>
          <span className="inline-flex items-center gap-1.5 text-slate-600">
            <span className="h-2.5 w-2.5 rounded-xs bg-indigo-600" />
            Promo Uplift
          </span>
        </div>
      </div>

      <div className="mt-6 flex h-56 items-end gap-2 sm:gap-3">
        {visibleData.map((point) => {
          const baseHeight = Math.round((point.baseline / MAX_TOTAL) * 100)
          const upliftHeight = Math.round((point.uplift / MAX_TOTAL) * 100)
          const isSelected = activePoint.week === point.week

          return (
            <button
              key={point.week}
              type="button"
              onClick={() => setSelectedWeek(point.week)}
              onMouseEnter={() => setSelectedWeek(point.week)}
              className="group flex h-full flex-1 flex-col items-center justify-end gap-2 focus:outline-none"
              aria-label={`${point.week}: $${point.baseline}K baseline and $${point.uplift}K uplift`}
            >
              <div className="flex w-full max-w-10 flex-1 flex-col justify-end gap-0.5">
                <div
                  style={{ height: `${upliftHeight}%` }}
                  className={`w-full rounded-t-md transition-colors ${
                    isSelected
                      ? 'bg-indigo-600'
                      : 'bg-indigo-500/85 group-hover:bg-indigo-600'
                  }`}
                />
                <div
                  style={{ height: `${baseHeight}%` }}
                  className={`w-full rounded-b-md transition-colors ${
                    isSelected
                      ? 'bg-slate-300'
                      : 'bg-slate-200 group-hover:bg-slate-300'
                  }`}
                />
              </div>
              <span
                className={`text-[11px] font-medium ${
                  isSelected ? 'text-indigo-700' : 'text-slate-500'
                }`}
              >
                {point.week}
              </span>
            </button>
          )
        })}
      </div>
    </section>
  )
}
