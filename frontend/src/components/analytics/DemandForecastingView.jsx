import { useEffect, useMemo, useState } from 'react'
import { apiClient } from '../../services/apiClient'
import { PlotlyChart } from './PlotlyChart'

const MONTHS = [
  { value: 1, label: 'January' },
  { value: 2, label: 'February' },
  { value: 3, label: 'March' },
  { value: 4, label: 'April' },
  { value: 5, label: 'May' },
  { value: 6, label: 'June' },
  { value: 7, label: 'July' },
  { value: 8, label: 'August' },
  { value: 9, label: 'September' },
  { value: 10, label: 'October' },
  { value: 11, label: 'November' },
  { value: 12, label: 'December' },
]

/**
 * Demand Forecasting view displaying real XGBoost evaluation results and live inference.
 */
export function DemandForecastingView({ navItem }) {
  const [summary, setSummary] = useState(null)
  const [error, setError] = useState('')
  const [productId, setProductId] = useState('PROD-001')
  const [region, setRegion] = useState('Northeast')
  const [month, setMonth] = useState(12)
  const [promoDiscount, setPromoDiscount] = useState(15)
  const [prediction, setPrediction] = useState(null)
  const [predicting, setPredicting] = useState(false)
  const [predictError, setPredictError] = useState('')

  useEffect(() => {
    let cancelled = false
    apiClient
      .getForecastSummary()
      .then((data) => {
        if (!cancelled) {
          setSummary(data)
          if (data.products?.length) setProductId(data.products[0].product_id)
          if (data.regions?.length) setRegion(data.regions[0])
        }
      })
      .catch((err) => {
        if (!cancelled) {
          setError(err.message || 'Failed to load XGBoost model summary.')
        }
      })

    return () => {
      cancelled = true
    }
  }, [])

  const handlePredict = async (e) => {
    e.preventDefault()
    setPredicting(true)
    setPredictError('')
    try {
      const res = await apiClient.predictDemand({
        product_id: productId,
        region,
        month: Number(month),
        promo_discount_pct: Number(promoDiscount),
      })
      setPrediction(res)
    } catch (err) {
      setPredictError(err.message || 'Demand prediction failed.')
    } finally {
      setPredicting(false)
    }
  }

  const categoryChartData = useMemo(() => {
    const rows = summary?.category_evaluation ?? []
    if (!rows.length) return []
    return [
      {
        x: rows.map((r) => r.category),
        y: rows.map((r) => r.actual_units),
        name: 'Actual Units (Holdout)',
        type: 'bar',
        marker: { color: '#94a3b8' },
      },
      {
        x: rows.map((r) => r.category),
        y: rows.map((r) => r.predicted_units),
        name: 'XGBoost Predicted',
        type: 'bar',
        marker: { color: '#4f46e5' },
      },
    ]
  }, [summary?.category_evaluation])

  const importanceChartData = useMemo(() => {
    const rows = [...(summary?.feature_importances ?? [])].reverse()
    if (!rows.length) return []
    return [
      {
        x: rows.map((r) => r.importance_pct),
        y: rows.map((r) => r.feature),
        type: 'bar',
        orientation: 'h',
        marker: { color: '#10b981' },
        hovertemplate: '<b>%{y}</b><br>Gain Share: %{x}%<extra></extra>',
      },
    ]
  }, [summary?.feature_importances])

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
          Loading trained XGBoost demand model results...
        </div>
      )}

      {summary && (
        <>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <div className="rounded-xl border border-slate-200/90 bg-white p-5 shadow-xs">
              <p className="text-xs font-medium text-slate-500">Trained Model</p>
              <p className="mt-2 text-lg font-bold text-slate-900">
                {summary.model_type}
              </p>
              <p className="mt-1 text-xs text-slate-500">
                {summary.evaluation.train_samples.toLocaleString()} train /{' '}
                {summary.evaluation.test_samples.toLocaleString()} test
              </p>
            </div>
            <div className="rounded-xl border border-slate-200/90 bg-white p-5 shadow-xs">
              <p className="text-xs font-medium text-slate-500">
                Holdout MAE / RMSE
              </p>
              <p className="mt-2 text-2xl font-bold text-slate-900">
                {summary.evaluation.mae} / {summary.evaluation.rmse}
              </p>
              <p className="mt-1 text-xs text-slate-500">
                Units per region-city-month
              </p>
            </div>
            <div className="rounded-xl border border-slate-200/90 bg-white p-5 shadow-xs">
              <p className="text-xs font-medium text-slate-500">
                Forecast Accuracy
              </p>
              <p className="mt-2 text-2xl font-bold text-indigo-700">
                {summary.evaluation.accuracy_pct}%
              </p>
              <p className="mt-1 text-xs text-slate-500">
                WAPE: {summary.evaluation.wape_pct}%
              </p>
            </div>
            <div className="rounded-xl border border-slate-200/90 bg-white p-5 shadow-xs">
              <p className="text-xs font-medium text-slate-500">
                Holdout R² &amp; Trees
              </p>
              <p className="mt-2 text-2xl font-bold text-slate-900">
                {summary.evaluation.r2}
              </p>
              <p className="mt-1 text-xs text-slate-500">
                Best iteration: {summary.evaluation.best_iteration} trees
              </p>
            </div>
          </div>

          <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
            <section className="rounded-xl border border-slate-200/90 bg-white p-6 shadow-xs lg:col-span-7">
              <h2 className="text-base font-semibold text-slate-900">
                Live XGBoost Demand Predictor
              </h2>
              <p className="mt-0.5 text-xs text-slate-500">
                Forecast monthly SKU demand via FastAPI POST /api/forecast/predict
              </p>

              <form onSubmit={handlePredict} className="mt-5 space-y-4">
                {predictError && (
                  <p className="rounded-lg bg-rose-50 px-3 py-2 text-xs text-rose-700">
                    {predictError}
                  </p>
                )}

                <div>
                  <label
                    htmlFor="fc-product"
                    className="block text-xs font-medium text-slate-700"
                  >
                    Product (SKU)
                  </label>
                  <select
                    id="fc-product"
                    value={productId}
                    onChange={(e) => setProductId(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
                  >
                    {summary.products.map((p) => (
                      <option key={p.product_id} value={p.product_id}>
                        {p.product_id} — {p.name} ({p.category}, ${p.price})
                      </option>
                    ))}
                  </select>
                </div>

                <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
                  <div>
                    <label
                      htmlFor="fc-region"
                      className="block text-xs font-medium text-slate-700"
                    >
                      Region
                    </label>
                    <select
                      id="fc-region"
                      value={region}
                      onChange={(e) => setRegion(e.target.value)}
                      className="mt-1 w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
                    >
                      {summary.regions.map((r) => (
                        <option key={r} value={r}>
                          {r}
                        </option>
                      ))}
                    </select>
                  </div>

                  <div>
                    <label
                      htmlFor="fc-month"
                      className="block text-xs font-medium text-slate-700"
                    >
                      Target Month
                    </label>
                    <select
                      id="fc-month"
                      value={month}
                      onChange={(e) => setMonth(Number(e.target.value))}
                      className="mt-1 w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
                    >
                      {MONTHS.map((m) => (
                        <option key={m.value} value={m.value}>
                          {m.label}
                        </option>
                      ))}
                    </select>
                  </div>

                  <div>
                    <label
                      htmlFor="fc-discount"
                      className="block text-xs font-medium text-slate-700"
                    >
                      Promo Discount (%)
                    </label>
                    <input
                      id="fc-discount"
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
                  {predicting ? 'Running XGBoost...' : 'Predict Demand'}
                </button>
              </form>
            </section>

            <section className="rounded-xl border border-slate-200/90 bg-white p-6 shadow-xs lg:col-span-5">
              <h2 className="text-base font-semibold text-slate-900">
                XGBoost Forecast Output
              </h2>
              {!prediction ? (
                <p className="mt-4 text-sm text-slate-500">
                  Choose a SKU, region, and target month to run live XGBoost
                  Booster inference.
                </p>
              ) : (
                <div className="mt-4 space-y-3">
                  <div className="rounded-xl border border-indigo-200 bg-indigo-50/70 p-4">
                    <p className="text-xs font-medium text-indigo-700">
                      {prediction.product_name} ({prediction.region})
                    </p>
                    <p className="mt-1 text-2xl font-bold text-slate-900">
                      {prediction.predicted_units} units
                    </p>
                    <p className="mt-1 text-xs text-slate-600">
                      Projected Revenue:{' '}
                      <strong className="text-slate-900">
                        ${prediction.predicted_revenue.toLocaleString()}
                      </strong>{' '}
                      at ${prediction.effective_price}/unit
                    </p>
                  </div>

                  <div className="grid grid-cols-2 gap-3 text-xs">
                    <div className="rounded-lg bg-slate-50 p-3">
                      <p className="text-slate-500">Baseline (0% Promo)</p>
                      <p className="mt-1 font-semibold text-slate-900">
                        {prediction.baseline_units} units
                      </p>
                    </div>
                    <div className="rounded-lg bg-slate-50 p-3">
                      <p className="text-slate-500">DC Stock Available</p>
                      <p
                        className={`mt-1 font-semibold ${
                          prediction.stock_coverage_ok
                            ? 'text-emerald-700'
                            : 'text-amber-700'
                        }`}
                      >
                        {prediction.stock_level} units (
                        {prediction.stock_coverage_ok ? 'Sufficient' : 'Low'})
                      </p>
                    </div>
                  </div>
                </div>
              )}
            </section>
          </div>

          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <section className="rounded-xl border border-slate-200/90 bg-white p-6 shadow-xs">
              <h2 className="text-base font-semibold text-slate-900">
                Holdout Test: Actual vs. Predicted by Category
              </h2>
              <p className="mt-0.5 mb-3 text-xs text-slate-500">
                Sum of 792 unseen validation observations
              </p>
              <PlotlyChart
                data={categoryChartData}
                height={300}
                layout={{
                  barmode: 'group',
                  margin: { t: 12, r: 16, b: 40, l: 52 },
                  legend: { orientation: 'h', y: 1.14, x: 0 },
                }}
              />
            </section>

            <section className="rounded-xl border border-slate-200/90 bg-white p-6 shadow-xs">
              <h2 className="text-base font-semibold text-slate-900">
                Top XGBoost Feature Importances (Gain %)
              </h2>
              <p className="mt-0.5 mb-3 text-xs text-slate-500">
                Features contributing most to demand split reduction
              </p>
              <PlotlyChart
                data={importanceChartData}
                height={300}
                layout={{
                  margin: { t: 10, r: 20, b: 34, l: 155 },
                  xaxis: { ticksuffix: '%' },
                  yaxis: { automargin: true },
                }}
              />
            </section>
          </div>
        </>
      )}
    </div>
  )
}
