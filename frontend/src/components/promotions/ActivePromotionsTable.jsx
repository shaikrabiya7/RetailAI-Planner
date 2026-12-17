import { useState } from 'react'

const STATUS_BADGE_STYLES = {
  Active: 'bg-emerald-50 text-emerald-700 ring-emerald-200',
  Scheduled: 'bg-indigo-50 text-indigo-700 ring-indigo-200',
  Draft: 'bg-slate-100 text-slate-600 ring-slate-200',
}

const FILTER_OPTIONS = ['All', 'Active', 'Scheduled', 'Draft']
const STATUS_OPTIONS = ['Active', 'Scheduled', 'Draft']

/**
 * Filterable promotion pipeline table connected to backend CRUD endpoints.
 */
export function ActivePromotionsTable({
  promotions,
  searchQuery,
  onUpdateStatus,
  onDeletePromotion,
}) {
  const [statusFilter, setStatusFilter] = useState('All')

  const normalizedQuery = searchQuery.trim().toLowerCase()
  const filteredPromotions = promotions.filter((promo) => {
    const matchesStatus =
      statusFilter === 'All' || promo.status === statusFilter
    const matchesQuery =
      !normalizedQuery ||
      promo.name.toLowerCase().includes(normalizedQuery) ||
      promo.category.toLowerCase().includes(normalizedQuery) ||
      promo.mechanic.toLowerCase().includes(normalizedQuery)
    return matchesStatus && matchesQuery
  })

  return (
    <section className="rounded-xl border border-slate-200/90 bg-white shadow-xs">
      <div className="flex flex-col gap-3 border-b border-slate-200 px-5 py-4 sm:flex-row sm:items-center sm:justify-between sm:px-6">
        <div>
          <h2 className="text-base font-semibold text-slate-900">
            Promotion Pipeline
          </h2>
          <p className="mt-0.5 text-xs text-slate-500">
            Live campaigns synced with FastAPI backend storage
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-1.5">
          {FILTER_OPTIONS.map((option) => (
            <button
              key={option}
              type="button"
              onClick={() => setStatusFilter(option)}
              className={`rounded-lg px-3 py-1.5 text-xs font-medium transition-colors ${
                statusFilter === option
                  ? 'bg-slate-900 text-white'
                  : 'bg-slate-100 text-slate-600 hover:bg-slate-200/70 hover:text-slate-900'
              }`}
            >
              {option}
            </button>
          ))}
        </div>
      </div>

      <div className="overflow-x-auto">
        <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
          <thead className="bg-slate-50 text-xs font-semibold tracking-wide text-slate-500 uppercase">
            <tr>
              <th scope="col" className="px-6 py-3.5">
                Campaign
              </th>
              <th scope="col" className="px-6 py-3.5">
                Category
              </th>
              <th scope="col" className="px-6 py-3.5">
                Mechanic
              </th>
              <th scope="col" className="px-6 py-3.5">
                Window
              </th>
              <th scope="col" className="px-6 py-3.5 text-right">
                Est. Lift
              </th>
              <th scope="col" className="px-6 py-3.5 text-right">
                Margin
              </th>
              <th scope="col" className="px-6 py-3.5">
                Status
              </th>
              {onDeletePromotion && (
                <th scope="col" className="px-6 py-3.5 text-right">
                  Action
                </th>
              )}
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100 bg-white">
            {filteredPromotions.length === 0 ? (
              <tr>
                <td
                  colSpan={onDeletePromotion ? 8 : 7}
                  className="px-6 py-10 text-center text-sm text-slate-500"
                >
                  No promotions match the current search or status filter.
                </td>
              </tr>
            ) : (
              filteredPromotions.map((promo) => (
                <tr
                  key={promo.id}
                  className="transition-colors hover:bg-slate-50/80"
                >
                  <td className="px-6 py-4 font-medium whitespace-nowrap text-slate-900">
                    {promo.name}
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-slate-600">
                    {promo.category}
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-slate-600">
                    {promo.mechanic}
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap text-slate-500">
                    {promo.window}
                  </td>
                  <td className="px-6 py-4 text-right font-semibold whitespace-nowrap text-emerald-700">
                    {promo.lift}
                  </td>
                  <td className="px-6 py-4 text-right whitespace-nowrap text-slate-700">
                    {promo.margin}
                  </td>
                  <td className="px-6 py-4 whitespace-nowrap">
                    {onUpdateStatus ? (
                      <select
                        aria-label={`Status for ${promo.name}`}
                        value={promo.status}
                        onChange={(e) =>
                          onUpdateStatus(promo.id, e.target.value)
                        }
                        className={`rounded-full px-2.5 py-0.5 text-xs font-medium ring-1 ring-inset focus:outline-none ${
                          STATUS_BADGE_STYLES[promo.status] ??
                          STATUS_BADGE_STYLES.Draft
                        }`}
                      >
                        {STATUS_OPTIONS.map((status) => (
                          <option key={status} value={status}>
                            {status}
                          </option>
                        ))}
                      </select>
                    ) : (
                      <span
                        className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium ring-1 ring-inset ${
                          STATUS_BADGE_STYLES[promo.status] ??
                          STATUS_BADGE_STYLES.Draft
                        }`}
                      >
                        {promo.status}
                      </span>
                    )}
                  </td>
                  {onDeletePromotion && (
                    <td className="px-6 py-4 text-right whitespace-nowrap">
                      <button
                        type="button"
                        onClick={() => onDeletePromotion(promo.id)}
                        className="text-xs font-medium text-slate-400 transition-colors hover:text-rose-600"
                      >
                        Remove
                      </button>
                    </td>
                  )}
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </section>
  )
}
