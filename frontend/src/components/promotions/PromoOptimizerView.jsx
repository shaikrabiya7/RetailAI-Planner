import { useEffect, useMemo, useState } from 'react'
import { apiClient } from '../../services/apiClient'
import { PlotlyChart } from '../analytics/PlotlyChart'

/**
 * Promotion Optimization view powered by SciPy HiGHS MILP solver.
 */
export function PromoOptimizerView({ navItem, onCreateDraft }) {
  const [summary, setSummary] = useState(null)
  const [solution, setSolution] = useState(null)
  const [error, setError] = useState('')
  const [budget, setBudget] = useState(1200)
  const [maxCampaigns, setMaxCampaigns] = useState(15)
  const [minMargin, setMinMargin] = useState(28)
  const [category, setCategory] = useState('All')
  const [solving, setSolving] = useState(false)
  const [solveError, setSolveError] = useState('')
  const [addedIds, setAddedIds] = useState([])

  useEffect(() => {
    let cancelled = false
    apiClient
      .getOptimizerSummary()
      .then((data) => {
        if (!cancelled) {
          setSummary(data)
          setSolution(data.default_solution)
        }
      })
      .catch((err) => {
        if (!cancelled) {
          setError(err.message || 'Failed to load MILP optimizer summary.')
        }
      })

    return () => {
      cancelled = true
    }
  }, [])

  const handleSolve = async (e) => {
    e.preventDefault()
    setSolving(true)
    setSolveError('')
    try {
      const res = await apiClient.runOptimization({
        budget: Number(budget),
        max_campaigns: Number(maxCampaigns),
        min_margin_pct: Number(minMargin),
        category,
      })
      setSolution(res)
    } catch (err) {
      setSolveError(err.message || 'MILP solve failed.')
    } finally {
      setSolving(false)
    }
  }

  const handleAddCampaign = async (item) => {
    if (addedIds.includes(item.product_id)) return
    const liftPct = (
      ((item.projected_units - item.baseline_units) / item.baseline_units) *
      100
    ).toFixed(1)
    await onCreateDraft({
      name: `${item.name} (${item.discount_pct}% Off)`,
      category: item.category,
      mechanic: `${item.discount_pct}% Off`,
      window: 'Optimal Cycle',
      lift: `+${liftPct}%`,
      margin: `${item.gross_margin_pct}%`,
      status: 'Draft',
    })
    setAddedIds((prev) => [...prev, item.product_id])
  }

  const sensitivityData = useMemo(() => {
    const sweep = summary?.budget_sensitivity ?? []
    if (!sweep.length) return []
    return [
      {
        x: sweep.map((s) => `$${s.budget}`),
        y: sweep.map((s) => s.revenue_lift),
        name: 'Revenue Lift ($)',
        type: 'scatter',
        mode: 'lines+markers',
        line: { color: '#4f46e5', width: 2.5 },
        marker: { size: 7, color: '#4f46e5' },
      },
      {
        x: sweep.map((s) => `$${s.budget}`),
        y: sweep.map((s) => s.budget_used),
        name: 'Budget Used ($)',
        type: 'bar',
        marker: { color: 'rgba(16, 185, 129, 0.35)' },
      },
    ]
  }, [summary?.budget_sensitivity])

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

      {!summary && !error && (
        <div className="rounded-xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-500">
          Loading MILP promotion optimization engine...
        </div>
      )}

      {summary && solution && (
        <>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <div className="rounded-xl border border-slate-200/90 bg-white p-5 shadow-xs">
              <p className="text-xs font-medium text-slate-500">
                Solver Status
              </p>
              <p className="mt-2 text-2xl font-bold text-emerald-700">
                {solution.status} ({solution.solve_time_ms}ms)
              </p>
              <p className="mt-1 text-xs text-slate-500">
                {solution.solver} • {solution.summary.selected_campaigns_count}{' '}
                SKUs selected
              </p>
            </div>
            <div className="rounded-xl border border-slate-200/90 bg-white p-5 shadow-xs">
              <p className="text-xs font-medium text-slate-500">
                Optimized Revenue Lift
              </p>
              <p className="mt-2 text-2xl font-bold text-indigo-700">
                +${solution.summary.revenue_lift.toLocaleString()}
              </p>
              <p className="mt-1 text-xs text-slate-500">
                +{solution.summary.revenue_lift_pct}% vs no-promo ($
                {solution.summary.optimized_revenue.toLocaleString()})
              </p>
            </div>
            <div className="rounded-xl border border-slate-200/90 bg-white p-5 shadow-xs">
              <p className="text-xs font-medium text-slate-500">
                Budget Utilized
              </p>
              <p className="mt-2 text-2xl font-bold text-slate-900">
                ${solution.summary.budget_used.toLocaleString()}
              </p>
              <p className="mt-1 text-xs text-slate-500">
                {solution.summary.budget_utilization_pct}% of $
                {solution.constraints.budget.toLocaleString()} cap
              </p>
            </div>
            <div className="rounded-xl border border-slate-200/90 bg-white p-5 shadow-xs">
              <p className="text-xs font-medium text-slate-500">
                Portfolio Margin &amp; Safety
              </p>
              <p className="mt-2 text-2xl font-bold text-slate-900">
                {solution.summary.portfolio_margin_pct}%
              </p>
              <p className="mt-1 text-xs text-emerald-700">
                0 stockout / margin violations (Greedy had{' '}
                {summary.evaluation_comparison.greedy_stockout_violations} stockout,{' '}
                {summary.evaluation_comparison.greedy_margin_violations} margin)
              </p>
            </div>
          </div>

          <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
            <section className="rounded-xl border border-slate-200/90 bg-white p-6 shadow-xs lg:col-span-5">
              <h2 className="text-base font-semibold text-slate-900">
                MILP Constraints &amp; Solver Controls
              </h2>
              <p className="mt-0.5 text-xs text-slate-500">
                Solves live via POST /api/optimizer/optimize across 500
                SKU-discount candidates
              </p>

              <form onSubmit={handleSolve} className="mt-5 space-y-4">
                {solveError && (
                  <p className="rounded-lg bg-rose-50 px-3 py-2 text-xs text-rose-700">
                    {solveError}
                  </p>
                )}

                <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                  <div>
                    <label
                      htmlFor="opt-budget"
                      className="block text-xs font-medium text-slate-700"
                    >
                      Markdown Budget ($)
                    </label>
                    <input
                      id="opt-budget"
                      type="number"
                      min={100}
                      max={50000}
                      step={100}
                      value={budget}
                      onChange={(e) => setBudget(e.target.value)}
                      className="mt-1 w-full rounded-lg border border-slate-200 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
                    />
                  </div>
                  <div>
                    <label
                      htmlFor="opt-max-cmp"
                      className="block text-xs font-medium text-slate-700"
                    >
                      Max Active Campaigns
                    </label>
                    <input
                      id="opt-max-cmp"
                      type="number"
                      min={1}
                      max={100}
                      value={maxCampaigns}
                      onChange={(e) => setMaxCampaigns(e.target.value)}
                      className="mt-1 w-full rounded-lg border border-slate-200 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
                    />
                  </div>
                </div>

                <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                  <div>
                    <label
                      htmlFor="opt-margin"
                      className="block text-xs font-medium text-slate-700"
                    >
                      Min Gross Margin Floor (%)
                    </label>
                    <input
                      id="opt-margin"
                      type="number"
                      min={5}
                      max={60}
                      step={1}
                      value={minMargin}
                      onChange={(e) => setMinMargin(e.target.value)}
                      className="mt-1 w-full rounded-lg border border-slate-200 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
                    />
                  </div>
                  <div>
                    <label
                      htmlFor="opt-cat"
                      className="block text-xs font-medium text-slate-700"
                    >
                      Category Scope
                    </label>
                    <select
                      id="opt-cat"
                      value={category}
                      onChange={(e) => setCategory(e.target.value)}
                      className="mt-1 w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
                    >
                      {summary.categories.map((cat) => (
                        <option key={cat} value={cat}>
                          {cat}
                        </option>
                      ))}
                    </select>
                  </div>
                </div>

                <button
                  type="submit"
                  disabled={solving}
                  className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-60"
                >
                  {solving ? 'Solving MILP...' : 'Run LP / MILP Optimization'}
                </button>
              </form>

              <div className="mt-5 border-t border-slate-100 pt-4">
                <p className="text-xs font-semibold text-slate-700">
                  Calibrated Category Elasticities (from CSVs)
                </p>
                <div className="mt-2 flex flex-wrap gap-2">
                  {Object.entries(summary.category_elasticities).map(
                    ([cat, val]) => (
                      <span
                        key={cat}
                        className="rounded-full bg-slate-100 px-2.5 py-1 text-[11px] font-medium text-slate-700"
                      >
                        {cat}: <strong>{val}</strong>
                      </span>
                    ),
                  )}
                </div>
              </div>
            </section>

            <section className="rounded-xl border border-slate-200/90 bg-white p-6 shadow-xs lg:col-span-7">
              <h2 className="text-base font-semibold text-slate-900">
                Budget Sensitivity Curve (MILP Sweep)
              </h2>
              <p className="mt-0.5 mb-3 text-xs text-slate-500">
                Optimal revenue lift &amp; markdown spend across budget caps (15
                max campaigns, 28% margin floor)
              </p>
              <PlotlyChart
                data={sensitivityData}
                height={290}
                layout={{
                  margin: { t: 12, r: 16, b: 36, l: 50 },
                  legend: { orientation: 'h', y: 1.14, x: 0 },
                  yaxis: { tickprefix: '$' },
                }}
              />
            </section>
          </div>

          <section className="overflow-hidden rounded-xl border border-slate-200/90 bg-white shadow-xs">
            <div className="border-b border-slate-200 px-6 py-4">
              <h2 className="text-base font-semibold text-slate-900">
                Optimal Selected Promotions ({solution.selected_campaigns.length})
              </h2>
              <p className="mt-0.5 text-xs text-slate-500">
                Exact discount allocations maximizing revenue within budget,
                margin, and DC stock limits
              </p>
            </div>
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
                <thead className="bg-slate-50 text-xs font-semibold tracking-wide text-slate-500 uppercase">
                  <tr>
                    <th className="px-6 py-3.5">Product</th>
                    <th className="px-6 py-3.5">Category</th>
                    <th className="px-6 py-3.5 text-right">Optimal Disc.</th>
                    <th className="px-6 py-3.5 text-right">Units (Base → Proj)</th>
                    <th className="px-6 py-3.5 text-right">DC Stock</th>
                    <th className="px-6 py-3.5 text-right">Promo Cost</th>
                    <th className="px-6 py-3.5 text-right">Margin</th>
                    <th className="px-6 py-3.5 text-right">Action</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 bg-white">
                  {solution.selected_campaigns.length === 0 ? (
                    <tr>
                      <td
                        colSpan={8}
                        className="px-6 py-8 text-center text-sm text-slate-500"
                      >
                        No discounted SKUs satisfy the current margin/budget
                        constraints.
                      </td>
                    </tr>
                  ) : (
                    solution.selected_campaigns.map((item) => {
                      const added = addedIds.includes(item.product_id)
                      return (
                        <tr key={item.product_id} className="hover:bg-slate-50/80">
                          <td className="px-6 py-3.5 font-medium whitespace-nowrap text-slate-900">
                            {item.name}{' '}
                            <span className="text-xs font-normal text-slate-400">
                              ({item.product_id})
                            </span>
                          </td>
                          <td className="px-6 py-3.5 whitespace-nowrap text-slate-600">
                            {item.category}
                          </td>
                          <td className="px-6 py-3.5 text-right whitespace-nowrap">
                            <span className="rounded-full bg-indigo-50 px-2.5 py-0.5 text-xs font-semibold text-indigo-700">
                              {item.discount_pct}% Off
                            </span>
                          </td>
                          <td className="px-6 py-3.5 text-right whitespace-nowrap text-slate-700">
                            {item.baseline_units} →{' '}
                            <strong className="text-emerald-700">
                              {item.projected_units}
                            </strong>
                          </td>
                          <td className="px-6 py-3.5 text-right whitespace-nowrap text-slate-600">
                            {item.stock_level}
                          </td>
                          <td className="px-6 py-3.5 text-right whitespace-nowrap text-slate-700">
                            ${item.promo_cost}
                          </td>
                          <td className="px-6 py-3.5 text-right whitespace-nowrap text-slate-700">
                            {item.gross_margin_pct}%
                          </td>
                          <td className="px-6 py-3.5 text-right whitespace-nowrap">
                            <button
                              type="button"
                              disabled={added}
                              onClick={() => handleAddCampaign(item)}
                              className={`rounded-lg px-2.5 py-1 text-xs font-medium ${
                                added
                                  ? 'bg-emerald-50 text-emerald-700'
                                  : 'bg-indigo-600 text-white hover:bg-indigo-700'
                              }`}
                            >
                              {added ? 'Draft Added' : 'Create Draft'}
                            </button>
                          </td>
                        </tr>
                      )
                    })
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
