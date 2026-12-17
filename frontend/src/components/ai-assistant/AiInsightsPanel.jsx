import { useState } from 'react'
import { SparklesIcon } from '../common/Icons'

const TONE_CLASSES = {
  indigo: 'bg-indigo-50 text-indigo-700',
  emerald: 'bg-emerald-50 text-emerald-700',
  amber: 'bg-amber-50 text-amber-700',
}

/**
 * AI insights card surfacing promotion optimization recommendations from backend data.
 */
export function AiInsightsPanel({ insights = [] }) {
  const [simulatedIds, setSimulatedIds] = useState([])

  const toggleSimulate = (id) => {
    setSimulatedIds((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev, id],
    )
  }

  return (
    <section className="flex flex-col rounded-xl border border-slate-200/90 bg-white p-5 shadow-xs sm:p-6">
      <div className="flex items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-indigo-50 text-indigo-600">
            <SparklesIcon className="h-4 w-4" />
          </div>
          <div>
            <h2 className="text-base font-semibold text-slate-900">
              AI Insights
            </h2>
            <p className="text-xs text-slate-500">
              Live scenario recommendations
            </p>
          </div>
        </div>
        <span className="rounded-full bg-slate-100 px-2.5 py-0.5 text-[11px] font-medium text-slate-600">
          {insights.length} Ready
        </span>
      </div>

      <div className="mt-4 flex-1 space-y-3">
        {insights.map((rec) => {
          const isSimulated = simulatedIds.includes(rec.id)
          return (
            <article
              key={rec.id}
              className="rounded-lg border border-slate-200/80 bg-slate-50/70 p-3.5 transition-colors hover:bg-slate-50"
            >
              <div className="flex items-center justify-between gap-2">
                <span
                  className={`rounded-full px-2 py-0.5 text-[11px] font-semibold ${
                    TONE_CLASSES[rec.tone] ?? TONE_CLASSES.indigo
                  }`}
                >
                  {rec.tag}
                </span>
                <span className="text-xs font-semibold text-slate-700">
                  {rec.impact}
                </span>
              </div>
              <h3 className="mt-2 text-sm font-semibold text-slate-900">
                {rec.title}
              </h3>
              <p className="mt-1 text-xs leading-relaxed text-slate-600">
                {rec.summary}
              </p>
              <div className="mt-3 flex justify-end">
                <button
                  type="button"
                  onClick={() => toggleSimulate(rec.id)}
                  className={`rounded-md px-2.5 py-1 text-xs font-medium transition-colors ${
                    isSimulated
                      ? 'bg-emerald-50 text-emerald-700 ring-1 ring-emerald-200'
                      : 'border border-slate-200 bg-white text-slate-700 hover:bg-slate-100'
                  }`}
                >
                  {isSimulated ? 'Queued in Scenario' : 'Simulate Impact'}
                </button>
              </div>
            </article>
          )
        })}
      </div>
    </section>
  )
}
