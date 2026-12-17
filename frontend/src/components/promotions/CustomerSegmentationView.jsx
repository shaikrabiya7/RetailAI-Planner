import { useEffect, useState } from 'react'
import { apiClient } from '../../services/apiClient'

const TONE_CLASSES = {
  emerald: 'bg-emerald-50 text-emerald-700 ring-emerald-200',
  indigo: 'bg-indigo-50 text-indigo-700 ring-indigo-200',
  amber: 'bg-amber-50 text-amber-700 ring-amber-200',
}

/**
 * Customer Segmentation page backed by the trained K-Means++ model and prediction API.
 */
export function CustomerSegmentationView({ navItem, searchQuery }) {
  const [summary, setSummary] = useState(null)
  const [error, setError] = useState('')
  const [age, setAge] = useState(42)
  const [spending, setSpending] = useState(2450)
  const [frequency, setFrequency] = useState(32)
  const [avgOrderValue, setAvgOrderValue] = useState(18.5)
  const [recencyDays, setRecencyDays] = useState(14)
  const [prediction, setPrediction] = useState(null)
  const [predicting, setPredicting] = useState(false)
  const [predictError, setPredictError] = useState('')

  useEffect(() => {
    let cancelled = false
    apiClient
      .getSegmentationSummary()
      .then((data) => {
        if (!cancelled) setSummary(data)
      })
      .catch((err) => {
        if (!cancelled) {
          setError(err.message || 'Failed to load segmentation model summary.')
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
      const res = await apiClient.predictCustomerSegment({
        age: Number(age),
        spending: Number(spending),
        purchase_frequency: Number(frequency),
        avg_order_value: Number(avgOrderValue),
        recency_days: Number(recencyDays),
      })
      setPrediction(res)
    } catch (err) {
      setPredictError(err.message || 'Prediction failed.')
    } finally {
      setPredicting(false)
    }
  }

  const normalized = searchQuery.trim().toLowerCase()
  const filteredClusters = (summary?.cluster_profiles ?? []).filter(
    (cluster) =>
      !normalized ||
      cluster.segment_name.toLowerCase().includes(normalized) ||
      cluster.top_category.toLowerCase().includes(normalized) ||
      cluster.recommended_mechanic.toLowerCase().includes(normalized),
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

      {!summary && !error && (
        <div className="rounded-xl border border-slate-200 bg-white p-8 text-center text-sm text-slate-500">
          Loading trained K-Means model results...
        </div>
      )}

      {summary && (
        <>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <div className="rounded-xl border border-slate-200/90 bg-white p-5 shadow-xs">
              <p className="text-xs font-medium text-slate-500">Trained Model</p>
              <p className="mt-2 text-2xl font-bold text-slate-900">
                {summary.model_type} (k={summary.n_clusters})
              </p>
              <p className="mt-1 text-xs text-slate-500">
                {summary.cleaning_report.cleaned_customers.toLocaleString()}{' '}
                customers •{' '}
                {summary.cleaning_report.cleaned_transactions.toLocaleString()}{' '}
                txns
              </p>
            </div>
            <div className="rounded-xl border border-slate-200/90 bg-white p-5 shadow-xs">
              <p className="text-xs font-medium text-slate-500">
                Silhouette Score
              </p>
              <p className="mt-2 text-2xl font-bold text-indigo-700">
                {summary.evaluation.silhouette_score}
              </p>
              <p className="mt-1 text-xs text-slate-500">
                Highest among k=3..6 candidates
              </p>
            </div>
            <div className="rounded-xl border border-slate-200/90 bg-white p-5 shadow-xs">
              <p className="text-xs font-medium text-slate-500">
                WCSS / Inertia
              </p>
              <p className="mt-2 text-2xl font-bold text-slate-900">
                {summary.evaluation.inertia.toLocaleString()}
              </p>
              <p className="mt-1 text-xs text-slate-500">
                Calinski-Harabasz: {summary.evaluation.calinski_harabasz_index}
              </p>
            </div>
            <div className="rounded-xl border border-slate-200/90 bg-white p-5 shadow-xs">
              <p className="text-xs font-medium text-slate-500">
                Davies-Bouldin Index
              </p>
              <p className="mt-2 text-2xl font-bold text-slate-900">
                {summary.evaluation.davies_bouldin_index}
              </p>
              <p className="mt-1 text-xs text-slate-500">
                {summary.cleaning_report.outliers_winsorized} outliers winsorized
              </p>
            </div>
          </div>

          <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
            <section className="rounded-xl border border-slate-200/90 bg-white p-6 shadow-xs lg:col-span-7">
              <h2 className="text-base font-semibold text-slate-900">
                Live Segment Predictor
              </h2>
              <p className="mt-0.5 text-xs text-slate-500">
                Predict customer segment via FastAPI POST /api/segmentation/predict
              </p>

              <form onSubmit={handlePredict} className="mt-5 space-y-4">
                {predictError && (
                  <p className="rounded-lg bg-rose-50 px-3 py-2 text-xs text-rose-700">
                    {predictError}
                  </p>
                )}

                <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
                  <div>
                    <label
                      htmlFor="seg-age"
                      className="block text-xs font-medium text-slate-700"
                    >
                      Age
                    </label>
                    <input
                      id="seg-age"
                      type="number"
                      min={18}
                      max={90}
                      value={age}
                      onChange={(e) => setAge(e.target.value)}
                      className="mt-1 w-full rounded-lg border border-slate-200 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
                    />
                  </div>
                  <div>
                    <label
                      htmlFor="seg-spending"
                      className="block text-xs font-medium text-slate-700"
                    >
                      Total Spending ($)
                    </label>
                    <input
                      id="seg-spending"
                      type="number"
                      min={0}
                      step="0.01"
                      value={spending}
                      onChange={(e) => setSpending(e.target.value)}
                      className="mt-1 w-full rounded-lg border border-slate-200 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
                    />
                  </div>
                  <div>
                    <label
                      htmlFor="seg-freq"
                      className="block text-xs font-medium text-slate-700"
                    >
                      Purchase Frequency
                    </label>
                    <input
                      id="seg-freq"
                      type="number"
                      min={1}
                      max={500}
                      value={frequency}
                      onChange={(e) => setFrequency(e.target.value)}
                      className="mt-1 w-full rounded-lg border border-slate-200 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
                    />
                  </div>
                </div>

                <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                  <div>
                    <label
                      htmlFor="seg-aov"
                      className="block text-xs font-medium text-slate-700"
                    >
                      Avg. Order Value ($)
                    </label>
                    <input
                      id="seg-aov"
                      type="number"
                      min={1}
                      step="0.01"
                      value={avgOrderValue}
                      onChange={(e) => setAvgOrderValue(e.target.value)}
                      className="mt-1 w-full rounded-lg border border-slate-200 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
                    />
                  </div>
                  <div>
                    <label
                      htmlFor="seg-recency"
                      className="block text-xs font-medium text-slate-700"
                    >
                      Recency (Days Since Last Purchase)
                    </label>
                    <input
                      id="seg-recency"
                      type="number"
                      min={0}
                      step="1"
                      value={recencyDays}
                      onChange={(e) => setRecencyDays(e.target.value)}
                      className="mt-1 w-full rounded-lg border border-slate-200 px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
                    />
                  </div>
                </div>

                <button
                  type="submit"
                  disabled={predicting}
                  className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-60"
                >
                  {predicting ? 'Predicting...' : 'Predict Customer Segment'}
                </button>
              </form>
            </section>

            <section className="rounded-xl border border-slate-200/90 bg-white p-6 shadow-xs lg:col-span-5">
              <h2 className="text-base font-semibold text-slate-900">
                Model Prediction Result
              </h2>
              {!prediction ? (
                <p className="mt-4 text-sm text-slate-500">
                  Submit customer attributes to compute centroid distances and
                  classify into a learned K-Means cluster.
                </p>
              ) : (
                <div className="mt-4 space-y-4">
                  <div className="rounded-xl border border-indigo-200 bg-indigo-50/70 p-4">
                    <p className="text-xs font-medium text-indigo-700">
                      Assigned Cluster #{prediction.cluster_id}
                    </p>
                    <p className="mt-1 text-xl font-bold text-slate-900">
                      {prediction.segment_name}
                    </p>
                    <p className="mt-1 text-xs text-slate-600">
                      Recommended Mechanic:{' '}
                      <strong className="text-slate-900">
                        {prediction.recommended_mechanic}
                      </strong>
                    </p>
                    <p className="mt-0.5 text-xs text-slate-600">
                      Euclidean Distance to Centroid:{' '}
                      <strong className="text-slate-900">
                        {prediction.distance_to_centroid}
                      </strong>
                    </p>
                  </div>

                  <div>
                    <p className="mb-2 text-xs font-semibold text-slate-700">
                      Centroid Distances (Standardized Space)
                    </p>
                    <div className="space-y-1.5">
                      {Object.entries(prediction.cluster_distances).map(
                        ([name, dist]) => (
                          <div
                            key={name}
                            className="flex items-center justify-between rounded-lg bg-slate-50 px-3 py-1.5 text-xs"
                          >
                            <span className="text-slate-700">{name}</span>
                            <span className="font-mono font-semibold text-slate-900">
                              {dist}
                            </span>
                          </div>
                        ),
                      )}
                    </div>
                  </div>
                </div>
              )}
            </section>
          </div>

          <section className="overflow-hidden rounded-xl border border-slate-200/90 bg-white shadow-xs">
            <div className="border-b border-slate-200 px-6 py-4">
              <h2 className="text-base font-semibold text-slate-900">
                Learned Cluster Profiles (n=1,000 Customers)
              </h2>
              <p className="mt-0.5 text-xs text-slate-500">
                Computed directly from trained K-Means centroids on cleaned
                customers.csv + transactions.csv
              </p>
            </div>
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
                <thead className="bg-slate-50 text-xs font-semibold tracking-wide text-slate-500 uppercase">
                  <tr>
                    <th className="px-6 py-3.5">Segment</th>
                    <th className="px-6 py-3.5 text-right">Customers</th>
                    <th className="px-6 py-3.5 text-right">Avg. Spend</th>
                    <th className="px-6 py-3.5 text-right">Avg. Freq</th>
                    <th className="px-6 py-3.5 text-right">Avg. Recency</th>
                    <th className="px-6 py-3.5">Top Category</th>
                    <th className="px-6 py-3.5">Recommended Mechanic</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 bg-white">
                  {filteredClusters.map((c) => (
                    <tr key={c.cluster_id} className="hover:bg-slate-50/80">
                      <td className="px-6 py-4 whitespace-nowrap">
                        <span
                          className={`inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-semibold ring-1 ring-inset ${
                            TONE_CLASSES[c.tone] ?? TONE_CLASSES.indigo
                          }`}
                        >
                          {c.segment_name}
                        </span>
                      </td>
                      <td className="px-6 py-4 text-right whitespace-nowrap text-slate-700">
                        {c.customer_count} ({c.share_pct}%)
                      </td>
                      <td className="px-6 py-4 text-right font-semibold whitespace-nowrap text-slate-900">
                        ${c.avg_spending.toLocaleString()}
                      </td>
                      <td className="px-6 py-4 text-right whitespace-nowrap text-slate-600">
                        {c.avg_frequency}
                      </td>
                      <td className="px-6 py-4 text-right whitespace-nowrap text-slate-600">
                        {c.avg_recency_days}d
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap text-slate-600">
                        {c.top_category}
                      </td>
                      <td className="px-6 py-4 whitespace-nowrap text-slate-700">
                        {c.recommended_mechanic}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </section>

          <section className="overflow-hidden rounded-xl border border-slate-200/90 bg-white shadow-xs">
            <div className="border-b border-slate-200 px-6 py-4">
              <h2 className="text-base font-semibold text-slate-900">
                K-Selection Evaluation (k = 2 to 6)
              </h2>
            </div>
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-slate-200 text-left text-sm">
                <thead className="bg-slate-50 text-xs font-semibold tracking-wide text-slate-500 uppercase">
                  <tr>
                    <th className="px-6 py-3">Clusters (k)</th>
                    <th className="px-6 py-3 text-right">Inertia (WCSS)</th>
                    <th className="px-6 py-3 text-right">Silhouette Score</th>
                    <th className="px-6 py-3 text-right">Davies-Bouldin</th>
                    <th className="px-6 py-3 text-right">Calinski-Harabasz</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 bg-white">
                  {summary.k_evaluations.map((row) => (
                    <tr
                      key={row.k}
                      className={
                        row.k === summary.n_clusters
                          ? 'bg-indigo-50/50 font-semibold'
                          : ''
                      }
                    >
                      <td className="px-6 py-3 whitespace-nowrap text-slate-900">
                        k = {row.k}{' '}
                        {row.k === summary.n_clusters && (
                          <span className="ml-1.5 rounded-full bg-indigo-100 px-2 py-0.5 text-[10px] text-indigo-700">
                            Selected
                          </span>
                        )}
                      </td>
                      <td className="px-6 py-3 text-right whitespace-nowrap text-slate-700">
                        {row.inertia.toLocaleString()}
                      </td>
                      <td className="px-6 py-3 text-right whitespace-nowrap text-indigo-700">
                        {row.silhouette_score}
                      </td>
                      <td className="px-6 py-3 text-right whitespace-nowrap text-slate-600">
                        {row.davies_bouldin_index}
                      </td>
                      <td className="px-6 py-3 text-right whitespace-nowrap text-slate-600">
                        {row.calinski_harabasz_index}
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
