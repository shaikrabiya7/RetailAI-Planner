import { useEffect, useState } from 'react'
import { apiClient } from '../../services/apiClient'

const TONE_BADGE_CLASSES = {
  emerald: 'bg-emerald-50 text-emerald-700 ring-emerald-200',
  indigo: 'bg-indigo-50 text-indigo-700 ring-indigo-200',
  amber: 'bg-amber-50 text-amber-700 ring-amber-200',
}

/**
 * Reusable backend-driven metric strip and searchable table view for sidebar modules.
 */
export function DataSectionView({ navItem, searchQuery, topSlot = null }) {
  const [config, setConfig] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    let cancelled = false
    setConfig(null)
    setError('')

    apiClient
      .getSectionData(navItem.id)
      .then((data) => {
        if (!cancelled) setConfig(data)
      })
      .catch((err) => {
        if (!cancelled) setError(err.message || 'Failed to load section data.')
      })

    return () => {
      cancelled = true
    }
  }, [navItem.id])

  const normalized = searchQuery.trim().toLowerCase()
  const filteredRows = (config?.rows ?? []).filter(
    (row) =>
      !normalized ||
      row.cells.some((cell) => cell.toLowerCase().includes(normalized)),
  )

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-slate-900">
          {navItem.label}
        </h1>
        <p className="mt-1 text-sm text-slate-500">{navItem.description}</p>
      </div>

      {error && (
        <div className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
          {error}
        </div>
      )}

      {!config && !error && (
        <div className="rounded-xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-500">
          Loading {navItem.label.toLowerCase()} from backend...
        </div>
      )}

      {config && (
        <>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
            {config.metrics.map((metric) => (
              <div
                key={metric.label}
                className="rounded-xl border border-slate-200/90 bg-white p-5 shadow-xs"
              >
                <p className="text-xs font-medium text-slate-500">
                  {metric.label}
                </p>
                <p className="mt-2 text-2xl font-bold tracking-tight text-slate-900">
                  {metric.value}
                </p>
                <p className="mt-1 text-xs text-slate-500">{metric.note}</p>
              </div>
            ))}
          </div>

          {topSlot}

          <section className="overflow-hidden rounded-xl border border-slate-200/90 bg-white shadow-xs">
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
                <thead className="bg-slate-50 text-xs font-semibold tracking-wide text-slate-500 uppercase">
                  <tr>
                    {config.columns.map((col) => (
                      <th key={col} scope="col" className="px-6 py-3.5">
                        {col}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 bg-white">
                  {filteredRows.length === 0 ? (
                    <tr>
                      <td
                        colSpan={config.columns.length}
                        className="px-6 py-10 text-center text-sm text-slate-500"
                      >
                        No records match "{searchQuery}".
                      </td>
                    </tr>
                  ) : (
                    filteredRows.map((row) => (
                      <tr
                        key={row.id}
                        className="transition-colors hover:bg-slate-50/80"
                      >
                        {row.cells.map((cell, index) => (
                          <td
                            key={`${row.id}-${index}`}
                            className={`px-6 py-4 whitespace-nowrap ${
                              index === 0
                                ? 'font-medium text-slate-900'
                                : 'text-slate-600'
                            }`}
                          >
                            {index === row.badgeCol ? (
                              <span
                                className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium ring-1 ring-inset ${
                                  TONE_BADGE_CLASSES[row.tone] ??
                                  TONE_BADGE_CLASSES.indigo
                                }`}
                              >
                                {cell}
                              </span>
                            ) : (
                              cell
                            )}
                          </td>
                        ))}
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </section>
        </>
      )}
    </div>
  )
}
