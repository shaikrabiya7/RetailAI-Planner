import { useEffect, useState } from 'react'
import { apiClient } from '../../services/apiClient'

/**
 * Product Recommendations view powered by trained Item-Based Collaborative Filtering.
 */
export function RecommendationsView({ navItem, searchQuery, onCreateDraft }) {
  const [summary, setSummary] = useState(null)
  const [error, setError] = useState('')
  const [mode, setMode] = useState('customer')
  const [customerId, setCustomerId] = useState('CUST-0001')
  const [productId, setProductId] = useState('PROD-012')
  const [topN, setTopN] = useState(5)
  const [result, setResult] = useState(null)
  const [predicting, setPredicting] = useState(false)
  const [predictError, setPredictError] = useState('')
  const [addedIds, setAddedIds] = useState([])

  useEffect(() => {
    let cancelled = false
    apiClient
      .getRecommendationSummary()
      .then((data) => {
        if (!cancelled) {
          setSummary(data)
          if (data.customers?.length) setCustomerId(data.customers[0].customer_id)
          if (data.products?.length) setProductId(data.products[0].product_id)
        }
      })
      .catch((err) => {
        if (!cancelled) {
          setError(err.message || 'Failed to load CF recommendation summary.')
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
      const payload =
        mode === 'customer'
          ? { mode: 'customer', customer_id: customerId, top_n: Number(topN) }
          : { mode: 'product', product_id: productId, top_n: Number(topN) }
      const data = await apiClient.predictRecommendations(payload)
      setResult(data)
    } catch (err) {
      setPredictError(err.message || 'Recommendation prediction failed.')
    } finally {
      setPredicting(false)
    }
  }

  const handleAddCampaign = async (item, key) => {
    if (addedIds.includes(key)) return
    await onCreateDraft(item)
    setAddedIds((prev) => [...prev, key])
  }

  const normalized = searchQuery.trim().toLowerCase()
  const visiblePairs = (summary?.top_pairs ?? []).filter(
    (pair) =>
      !normalized ||
      pair.product_a_name.toLowerCase().includes(normalized) ||
      pair.product_b_name.toLowerCase().includes(normalized) ||
      pair.product_a_category.toLowerCase().includes(normalized),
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
          Loading trained Collaborative Filtering model results...
        </div>
      )}

      {summary && (
        <>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <div className="rounded-xl border border-slate-200/90 bg-white p-5 shadow-xs">
              <p className="text-xs font-medium text-slate-500">
                Interaction Matrix
              </p>
              <p className="mt-2 text-2xl font-bold text-slate-900">
                {summary.cleaning_report.unique_user_item_pairs.toLocaleString()}
              </p>
              <p className="mt-1 text-xs text-slate-500">
                {summary.cleaning_report.unique_customers} buyers ×{' '}
                {summary.cleaning_report.unique_products} SKUs (
                {summary.cleaning_report.sparsity_pct}% sparse)
              </p>
            </div>
            <div className="rounded-xl border border-slate-200/90 bg-white p-5 shadow-xs">
              <p className="text-xs font-medium text-slate-500">
                CF Hit Rate @ 10
              </p>
              <p className="mt-2 text-2xl font-bold text-indigo-700">
                {summary.evaluation.cf_at_10.hit_rate}%
              </p>
              <p className="mt-1 text-xs text-slate-500">
                Baseline: {summary.evaluation.popularity_baseline_at_10.hit_rate}%
                ({summary.evaluation.evaluated_users} users)
              </p>
            </div>
            <div className="rounded-xl border border-slate-200/90 bg-white p-5 shadow-xs">
              <p className="text-xs font-medium text-slate-500">
                CF NDCG @ 10
              </p>
              <p className="mt-2 text-2xl font-bold text-slate-900">
                {summary.evaluation.cf_at_10.ndcg}
              </p>
              <p className="mt-1 text-xs text-slate-500">
                CF@5 Hit Rate: {summary.evaluation.cf_at_5.hit_rate}%
              </p>
            </div>
            <div className="rounded-xl border border-slate-200/90 bg-white p-5 shadow-xs">
              <p className="text-xs font-medium text-slate-500">
                Catalog Coverage @ 10
              </p>
              <p className="mt-2 text-2xl font-bold text-emerald-700">
                {summary.evaluation.cf_at_10.coverage_pct}%
              </p>
              <p className="mt-1 text-xs text-slate-500">
                Popularity baseline:{' '}
                {summary.evaluation.popularity_baseline_at_10.coverage_pct}%
              </p>
            </div>
          </div>

          <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
            <section className="rounded-xl border border-slate-200/90 bg-white p-6 shadow-xs lg:col-span-5">
              <h2 className="text-base font-semibold text-slate-900">
                Live Collaborative Filtering Recommender
              </h2>
              <p className="mt-0.5 text-xs text-slate-500">
                Query POST /api/recommendations/predict using saved similarity
                matrices
              </p>

              <div className="mt-4 inline-flex rounded-lg border border-slate-200 bg-slate-50 p-0.5">
                {[
                  { id: 'customer', label: 'By Customer ID' },
                  { id: 'product', label: 'By Anchor Product' },
                ].map((opt) => (
                  <button
                    key={opt.id}
                    type="button"
                    onClick={() => setMode(opt.id)}
                    className={`rounded-md px-3 py-1.5 text-xs font-medium transition-colors ${
                      mode === opt.id
                        ? 'bg-white text-slate-900 shadow-xs'
                        : 'text-slate-600 hover:text-slate-900'
                    }`}
                  >
                    {opt.label}
                  </button>
                ))}
              </div>

              <form onSubmit={handlePredict} className="mt-4 space-y-4">
                {predictError && (
                  <p className="rounded-lg bg-rose-50 px-3 py-2 text-xs text-rose-700">
                    {predictError}
                  </p>
                )}

                {mode === 'customer' ? (
                  <div>
                    <label
                      htmlFor="cf-customer"
                      className="block text-xs font-medium text-slate-700"
                    >
                      Customer ID
                    </label>
                    <select
                      id="cf-customer"
                      value={customerId}
                      onChange={(e) => setCustomerId(e.target.value)}
                      className="mt-1 w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
                    >
                      {summary.customers.map((c) => (
                        <option key={c.customer_id} value={c.customer_id}>
                          {c.customer_id} — {c.location} ({c.preferred_category})
                        </option>
                      ))}
                    </select>
                  </div>
                ) : (
                  <div>
                    <label
                      htmlFor="cf-product"
                      className="block text-xs font-medium text-slate-700"
                    >
                      Anchor Product
                    </label>
                    <select
                      id="cf-product"
                      value={productId}
                      onChange={(e) => setProductId(e.target.value)}
                      className="mt-1 w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
                    >
                      {summary.products.map((p) => (
                        <option key={p.product_id} value={p.product_id}>
                          {p.product_id} — {p.name} ({p.category})
                        </option>
                      ))}
                    </select>
                  </div>
                )}

                <div>
                  <label
                    htmlFor="cf-topn"
                    className="block text-xs font-medium text-slate-700"
                  >
                    Top-N Recommendations
                  </label>
                  <select
                    id="cf-topn"
                    value={topN}
                    onChange={(e) => setTopN(Number(e.target.value))}
                    className="mt-1 w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none"
                  >
                    {[3, 5, 8, 10].map((n) => (
                      <option key={n} value={n}>
                        Top {n}
                      </option>
                    ))}
                  </select>
                </div>

                <button
                  type="submit"
                  disabled={predicting}
                  className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-60"
                >
                  {predicting ? 'Scoring...' : 'Generate Recommendations'}
                </button>
              </form>
            </section>

            <section className="rounded-xl border border-slate-200/90 bg-white p-6 shadow-xs lg:col-span-7">
              <h2 className="text-base font-semibold text-slate-900">
                Collaborative Filtering Output
              </h2>

              {!result ? (
                <p className="mt-4 text-sm text-slate-500">
                  Select a customer or anchor product to compute real-time item
                  similarity recommendations.
                </p>
              ) : (
                <div className="mt-4 space-y-4">
                  <div className="rounded-lg border border-slate-200 bg-slate-50 p-3.5 text-xs">
                    <p className="font-semibold text-slate-800">
                      Target: {result.target_label}
                    </p>
                    <p className="mt-1 text-slate-600">
                      Observed History:{' '}
                      {result.purchased_history.slice(0, 4).join(' • ')}
                    </p>
                  </div>

                  <div className="space-y-2.5">
                    {result.recommendations.map((rec, idx) => {
                      const actionKey = `rec-${result.target_id}-${rec.product_id}`
                      const added = addedIds.includes(actionKey)
                      return (
                        <div
                          key={rec.product_id}
                          className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-slate-200/80 p-3.5 hover:bg-slate-50/70"
                        >
                          <div className="min-w-0">
                            <p className="text-sm font-semibold text-slate-900">
                              #{idx + 1} {rec.name}{' '}
                              <span className="text-xs font-normal text-slate-500">
                                ({rec.product_id} • {rec.category})
                              </span>
                            </p>
                            <p className="mt-0.5 text-xs text-slate-600">
                              {rec.reason} • ${rec.price} • Stock:{' '}
                              {rec.stock_level} ({rec.stock_status})
                            </p>
                          </div>

                          <div className="flex items-center gap-2.5">
                            <span className="rounded-full bg-indigo-50 px-2.5 py-0.5 text-xs font-semibold text-indigo-700">
                              Score {rec.score}
                            </span>
                            <button
                              type="button"
                              disabled={added}
                              onClick={() =>
                                handleAddCampaign(
                                  {
                                    name: `${rec.name} CF Promo`,
                                    category: rec.category,
                                    mechanic: '15% Targeted Offer',
                                    window: 'Next Cycle',
                                    lift: '+14.5%',
                                    margin: `${rec.profit_margin}%`,
                                    status: 'Draft',
                                  },
                                  actionKey,
                                )
                              }
                              className={`rounded-lg px-2.5 py-1 text-xs font-medium ${
                                added
                                  ? 'bg-emerald-50 text-emerald-700'
                                  : 'border border-slate-200 bg-white text-slate-700 hover:bg-slate-100'
                              }`}
                            >
                              {added ? 'Draft Added' : 'Add to Campaign'}
                            </button>
                          </div>
                        </div>
                      )
                    })}
                  </div>
                </div>
              )}
            </section>
          </div>

          <section className="space-y-3">
            <div>
              <h2 className="text-base font-semibold text-slate-900">
                Top Learned Co-Purchase Pairs (Item-Item Cosine Similarity)
              </h2>
              <p className="text-xs text-slate-500">
                Extracted directly from the 10,000-transaction similarity matrix
              </p>
            </div>
            <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
              {visiblePairs.map((pair) => {
                const pairKey = `${pair.product_a_id}-${pair.product_b_id}`
                const added = addedIds.includes(pairKey)
                return (
                  <article
                    key={pairKey}
                    className="flex flex-col justify-between rounded-xl border border-slate-200/90 bg-white p-5 shadow-xs"
                  >
                    <div>
                      <div className="flex items-center justify-between gap-2">
                        <span className="rounded-full bg-indigo-50 px-2.5 py-0.5 text-xs font-semibold text-indigo-700">
                          {pair.product_a_category}
                        </span>
                        <span className="text-xs font-semibold text-emerald-700">
                          Cosine {pair.similarity} • {pair.co_buyers} co-buyers
                        </span>
                      </div>
                      <h3 className="mt-3 text-sm font-semibold text-slate-900">
                        {pair.product_a_name} + {pair.product_b_name}
                      </h3>
                    </div>

                    <div className="mt-4 flex items-center justify-between border-t border-slate-100 pt-3">
                      <span className="text-xs text-slate-500">
                        {pair.product_a_id} &amp; {pair.product_b_id}
                      </span>
                      <button
                        type="button"
                        disabled={added}
                        onClick={() =>
                          handleAddCampaign(
                            {
                              name: `${pair.product_a_name} + ${pair.product_b_name} Bundle`,
                              category: pair.product_a_category,
                              mechanic: '15% Bundle Off',
                              window: 'Next Cycle',
                              lift: '+17.2%',
                              margin: '32.4%',
                              status: 'Draft',
                            },
                            pairKey,
                          )
                        }
                        className={`rounded-lg px-3 py-1.5 text-xs font-medium ${
                          added
                            ? 'bg-emerald-50 text-emerald-700 ring-1 ring-emerald-200'
                            : 'bg-indigo-600 text-white hover:bg-indigo-700'
                        }`}
                      >
                        {added ? 'Bundle Added' : 'Create Bundle Draft'}
                      </button>
                    </div>
                  </article>
                )
              })}
            </div>
          </section>
        </>
      )}
    </div>
  )
}
