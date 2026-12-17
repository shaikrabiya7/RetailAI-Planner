import { useEffect, useState } from 'react'
import { apiClient } from '../../services/apiClient'

const RISK_BADGE_STYLES = {
  Optimal: 'bg-emerald-50 text-emerald-700 ring-emerald-200',
  Overstock: 'bg-sky-50 text-sky-700 ring-sky-200',
  'Low Cover': 'bg-amber-50 text-amber-700 ring-amber-200',
  'At Risk': 'bg-rose-50 text-rose-700 ring-rose-200',
}

const RISK_FILTERS = ['All', 'At Risk', 'Low Cover', 'Overstock', 'Optimal']

/**
 * Inventory Management view displaying rule-based risk analysis across 100 SKUs and live rule evaluation.
 */
export function InventoryAnalysisView({ navItem, searchQuery }) {
  const [summary, setSummary] = useState(null)
  const [error, setError] = useState('')
  const [riskFilter, setRiskFilter] = useState('All')
  const [productId, setProductId] = useState('PROD-004')
  const [stockLevel, setStockLevel] = useState(16)
  const [reorderPoint, setReorderPoint] = useState(40)
  const [dailyDemand, setDailyDemand] = useState(1.21)
  const [promoDiscount, setPromoDiscount] = useState(0)
  const [prediction, setPrediction] = useState(null)
  const [predicting, setPredicting] = useState(false)
  const [predictError, setPredictError] = useState('')

  useEffect(() => {
    let cancelled = false
    apiClient
      .getInventorySummary()
      .then((data) => {
        if (!cancelled) {
          setSummary(data)
          const first = data.sku_records?.[0]
          if (first) {
            setProductId(first.product_id)
            setStockLevel(first.stock_level)
            setReorderPoint(first.reorder_point)
            setDailyDemand(first.avg_daily_demand)
            setPromoDiscount(first.active_promo_discount)
          }
        }
      })
      .catch((err) => {
        if (!cancelled) {
          setError(err.message || 'Failed to load inventory rule summary.')
        }
      })

    return () => {
      cancelled = true
    }
  }, [])

  const handleSelectSku = (pid) => {
    setProductId(pid)
    const match = summary?.sku_records?.find((r) => r.product_id === pid)
    if (match) {
      setStockLevel(match.stock_level)
      setReorderPoint(match.reorder_point)
      setDailyDemand(match.avg_daily_demand)
      setPromoDiscount(match.active_promo_discount)
    }
  }

  const handlePredict = async (e) => {
    e.preventDefault()
    setPredicting(true)
    setPredictError('')
    try {
      const res = await apiClient.predictInventory({
        product_id: productId,
        stock_level: Number(stockLevel),
        reorder_point: Number(reorderPoint),
        avg_daily_demand: Number(dailyDemand),
        promo_discount_pct: Number(promoDiscount),
      })
      setPrediction(res)
    } catch (err) {
      setPredictError(err.message || 'Inventory rule evaluation failed.')
    } finally {
      setPredicting(false)
    }
  }

  const normalized = searchQuery.trim().toLowerCase()
  const filteredSkus = (summary?.sku_records ?? []).filter((row) => {
    const matchesRisk = riskFilter === 'All' || row.risk_status === riskFilter
    const matchesSearch =
      !normalized ||
      row.name.toLowerCase().includes(normalized) ||
      row.product_id.toLowerCase().includes(normalized) ||
      row.category.toLowerCase().includes(normalized) ||
      row.warehouse.toLowerCase().includes(normalized)
    return matchesRisk && matchesSearch
  })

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
          Loading rule-based inventory analysis...
        </div>
      )}

      {summary && (
        <>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <div className="rounded-xl border border-slate-200/90 bg-white p-5 shadow-xs">
              <p className="text-xs font-medium text-slate-500">
                Total Stock &amp; Value
              </p>
              <p className="mt-2 text-2xl font-bold text-slate-900">
                {summary.portfolio_summary.total_stock_units.toLocaleString()}{' '}
                units
              </p>
              <p className="mt-1 text-xs text-slate-500">
                Cost value: $
                {summary.portfolio_summary.total_inventory_value.toLocaleString()}
              </p>
            </div>
            <div className="rounded-xl border border-slate-200/90 bg-white p-5 shadow-xs">
              <p className="text-xs font-medium text-slate-500">
                Rule Alignment (vs DC)
              </p>
              <p className="mt-2 text-2xl font-bold text-emerald-700">
                {summary.evaluation.dc_label_alignment_accuracy_pct}%
              </p>
              <p className="mt-1 text-xs text-slate-500">
                Macro F1: {summary.evaluation.macro_f1} ({summary.evaluation.evaluated_skus}{' '}
                SKUs)
              </p>
            </div>
            <div className="rounded-xl border border-slate-200/90 bg-white p-5 shadow-xs">
              <p className="text-xs font-medium text-slate-500">
                Risk &amp; Cover Alerts
              </p>
              <p className="mt-2 text-2xl font-bold text-rose-700">
                {(summary.portfolio_summary.risk_counts['At Risk'] ?? 0) +
                  (summary.portfolio_summary.risk_counts['Low Cover'] ?? 0)}{' '}
                SKUs
              </p>
              <p className="mt-1 text-xs text-slate-500">
                {summary.portfolio_summary.risk_counts['At Risk'] ?? 0} At Risk
                • {summary.portfolio_summary.risk_counts['Low Cover'] ?? 0} Low
                Cover
              </p>
            </div>
            <div className="rounded-xl border border-slate-200/90 bg-white p-5 shadow-xs">
              <p className="text-xs font-medium text-slate-500">
                Recommended Reorder
              </p>
              <p className="mt-2 text-2xl font-bold text-indigo-700">
                {summary.portfolio_summary.total_recommended_reorder_units} units
              </p>
              <p className="mt-1 text-xs text-slate-500">
                Est. restock: $
                {summary.portfolio_summary.total_estimated_restock_cost}
              </p>
            </div>
          </div>

          <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
            <section className="rounded-xl border border-slate-200/90 bg-white p-6 shadow-xs lg:col-span-7">
              <h2 className="text-base font-semibold text-slate-900">
                Live Rule-Based Inventory Analyzer
              </h2>
              <p className="mt-0.5 text-xs text-slate-500">
                Evaluate stock risk &amp; replenishment via FastAPI POST
                /api/inventory/predict
              </p>

              <form onSubmit={handlePredict} className="mt-5 space-y-4">
                {predictError && (
                  <p className="rounded-lg bg-rose-50 px-3 py-2 text-xs text-rose-700">
                    {predictError}
                  </p>
                )}

                <div>
                  <label
                    htmlFor="inv-sku"
                    className="block text-xs font-medium text-slate-700"
                  >
                    Product (SKU)
                  </label>
                  <select
                    id="inv-sku"
                    value={productId}
                    onChange={(e) => handleSelectSku(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
                  >
                    {summary.sku_records.map((item) => (
                      <option key={item.product_id} value={item.product_id}>
                        {item.product_id} — {item.name} ({item.warehouse})
                      </option>
                    ))}
                  </select>
                </div>

                <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
                  <div>
                    <label
                      htmlFor="inv-stock"
                      className="block text-xs font-medium text-slate-700"
                    >
                      Stock Level
                    </label>
                    <input
                      id="inv-stock"
                      type="number"
                      min={0}
                      value={stockLevel}
                      onChange={(e) => setStockLevel(e.target.value)}
                      className="mt-1 w-full rounded-lg border border-slate-200 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
                    />
                  </div>
                  <div>
                    <label
                      htmlFor="inv-reorder"
                      className="block text-xs font-medium text-slate-700"
                    >
                      Reorder Point
                    </label>
                    <input
                      id="inv-reorder"
                      type="number"
                      min={1}
                      value={reorderPoint}
                      onChange={(e) => setReorderPoint(e.target.value)}
                      className="mt-1 w-full rounded-lg border border-slate-200 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
                    />
                  </div>
                  <div>
                    <label
                      htmlFor="inv-demand"
                      className="block text-xs font-medium text-slate-700"
                    >
                      Daily Demand
                    </label>
                    <input
                      id="inv-demand"
                      type="number"
                      min={0.1}
                      step="0.1"
                      value={dailyDemand}
                      onChange={(e) => setDailyDemand(e.target.value)}
                      className="mt-1 w-full rounded-lg border border-slate-200 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
                    />
                  </div>
                  <div>
                    <label
                      htmlFor="inv-promo"
                      className="block text-xs font-medium text-slate-700"
                    >
                      Promo Disc (%)
                    </label>
                    <input
                      id="inv-promo"
                      type="number"
                      min={0}
                      max={50}
                      step={5}
                      value={promoDiscount}
                      onChange={(e) => setPromoDiscount(e.target.value)}
                      className="mt-1 w-full rounded-lg border border-slate-200 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
                    />
                  </div>
                </div>

                <button
                  type="submit"
                  disabled={predicting}
                  className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-60"
                >
                  {predicting ? 'Evaluating Rules...' : 'Evaluate Inventory Rules'}
                </button>
              </form>
            </section>

            <section className="rounded-xl border border-slate-200/90 bg-white p-6 shadow-xs lg:col-span-5">
              <h2 className="text-base font-semibold text-slate-900">
                Rule Engine Decision
              </h2>
              {!prediction ? (
                <p className="mt-4 text-sm text-slate-500">
                  Run a rule evaluation to inspect days of cover, replenishment
                  quantities, and the exact rules triggered.
                </p>
              ) : (
                <div className="mt-4 space-y-3">
                  <div className="rounded-xl border border-slate-200 bg-slate-50 p-4">
                    <div className="flex items-center justify-between gap-2">
                      <span
                        className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-semibold ring-1 ring-inset ${
                          RISK_BADGE_STYLES[prediction.risk_status] ??
                          RISK_BADGE_STYLES.Optimal
                        }`}
                      >
                        {prediction.risk_status} ({prediction.priority})
                      </span>
                      <span className="text-xs font-medium text-slate-600">
                        {prediction.days_of_cover} days cover
                      </span>
                    </div>
                    <p className="mt-2 text-base font-bold text-slate-900">
                      Action: {prediction.recommended_action}
                    </p>
                    <p className="mt-1 text-xs text-slate-600">
                      Recommended Reorder:{' '}
                      <strong>{prediction.recommended_reorder_qty} units</strong>{' '}
                      (${prediction.estimated_restock_cost}) • Promo Eligible:{' '}
                      <strong>{prediction.promo_eligible ? 'Yes' : 'Hold'}</strong>
                    </p>
                  </div>

                  <div>
                    <p className="mb-1.5 text-xs font-semibold text-slate-700">
                      Triggered Rules
                    </p>
                    <ul className="space-y-1 text-xs text-slate-600">
                      {prediction.triggered_rules.map((rule) => (
                        <li
                          key={rule}
                          className="rounded-md bg-slate-50 px-2.5 py-1.5 font-mono text-[11px]"
                        >
                          {rule}
                        </li>
                      ))}
                    </ul>
                  </div>
                </div>
              )}
            </section>
          </div>

          <section className="overflow-hidden rounded-xl border border-slate-200/90 bg-white shadow-xs">
            <div className="flex flex-col gap-3 border-b border-slate-200 px-6 py-4 sm:flex-row sm:items-center sm:justify-between">
              <div>
                <h2 className="text-base font-semibold text-slate-900">
                  SKU Inventory Classification ({filteredSkus.length} of{' '}
                  {summary.sku_records.length})
                </h2>
                <p className="mt-0.5 text-xs text-slate-500">
                  Evaluated from inventory.csv, products.csv, transactions.csv,
                  regional_sales.csv, and campaigns.csv
                </p>
              </div>
              <div className="flex flex-wrap gap-1.5">
                {RISK_FILTERS.map((opt) => (
                  <button
                    key={opt}
                    type="button"
                    onClick={() => setRiskFilter(opt)}
                    className={`rounded-lg px-3 py-1.5 text-xs font-medium transition-colors ${
                      riskFilter === opt
                        ? 'bg-slate-900 text-white'
                        : 'bg-slate-100 text-slate-600 hover:bg-slate-200/70'
                    }`}
                  >
                    {opt}
                  </button>
                ))}
              </div>
            </div>

            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
                <thead className="bg-slate-50 text-xs font-semibold tracking-wide text-slate-500 uppercase">
                  <tr>
                    <th className="px-6 py-3.5">SKU / Product</th>
                    <th className="px-6 py-3.5">Warehouse</th>
                    <th className="px-6 py-3.5 text-right">Stock / ROP</th>
                    <th className="px-6 py-3.5 text-right">Days Cover</th>
                    <th className="px-6 py-3.5 text-right">Reorder Qty</th>
                    <th className="px-6 py-3.5">Rule Action</th>
                    <th className="px-6 py-3.5">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 bg-white">
                  {filteredSkus.slice(0, 25).map((row) => (
                    <tr key={row.product_id} className="hover:bg-slate-50/80">
                      <td className="px-6 py-3.5 font-medium whitespace-nowrap text-slate-900">
                        {row.name}{' '}
                        <span className="text-xs font-normal text-slate-400">
                          ({row.product_id})
                        </span>
                      </td>
                      <td className="px-6 py-3.5 whitespace-nowrap text-slate-600">
                        {row.warehouse}
                      </td>
                      <td className="px-6 py-3.5 text-right whitespace-nowrap text-slate-700">
                        {row.stock_level} / {row.reorder_point}
                      </td>
                      <td className="px-6 py-3.5 text-right whitespace-nowrap text-slate-600">
                        {row.days_of_cover}d
                      </td>
                      <td className="px-6 py-3.5 text-right whitespace-nowrap text-slate-700">
                        {row.recommended_reorder_qty}
                      </td>
                      <td className="px-6 py-3.5 whitespace-nowrap text-slate-700">
                        {row.recommended_action}
                      </td>
                      <td className="px-6 py-3.5 whitespace-nowrap">
                        <span
                          className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium ring-1 ring-inset ${
                            RISK_BADGE_STYLES[row.risk_status] ??
                            RISK_BADGE_STYLES.Optimal
                          }`}
                        >
                          {row.risk_status}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>
        </>
      )}
    </div>
  )
}
