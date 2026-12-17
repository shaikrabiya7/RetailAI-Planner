import { AiInsightsPanel } from '../components/ai-assistant/AiInsightsPanel'
import { DashboardCharts } from '../components/analytics/DashboardCharts'
import { KpiGrid } from '../components/analytics/KpiGrid'
import { RevenueUpliftChart } from '../components/analytics/RevenueUpliftChart'
import { SearchIcon } from '../components/common/Icons'
import { ActivePromotionsTable } from '../components/promotions/ActivePromotionsTable'

/**
 * Main SaaS dashboard view combining backend KPIs, Plotly charts, uplift chart, AI insights, and promo pipeline.
 */
export function DashboardPage({
  kpis,
  charts,
  weeklySeries,
  insights,
  promotions,
  searchQuery,
  onSearchChange,
  onUpdateStatus,
  onDeletePromotion,
}) {
  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">
            Promotion Overview
          </h1>
          <p className="mt-1 text-sm text-slate-500">
            Monitor live promotional lift, margin guardrails, and AI-guided
            campaigns across stores.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <span className="inline-flex items-center rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 shadow-2xs">
            Region: North America
          </span>
          <span className="inline-flex items-center rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 shadow-2xs">
            Cycle: Q4 2026
          </span>
        </div>
      </div>

      <div className="relative md:hidden">
        <SearchIcon className="pointer-events-none absolute top-1/2 left-3 h-4 w-4 -translate-y-1/2 text-slate-400" />
        <input
          type="search"
          value={searchQuery}
          onChange={(e) => onSearchChange(e.target.value)}
          placeholder="Search campaigns, categories, SKUs..."
          aria-label="Search campaigns, categories, or SKUs"
          className="w-full rounded-lg border border-slate-200 bg-white py-2 pr-3 pl-9 text-sm text-slate-900 placeholder:text-slate-400 focus:border-indigo-500 focus:ring-2 focus:ring-indigo-500/20 focus:outline-none"
        />
      </div>

      <KpiGrid metrics={kpis} />

      <DashboardCharts charts={charts} />

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-12">
        <div className="xl:col-span-8">
          <RevenueUpliftChart series={weeklySeries} />
        </div>
        <div className="xl:col-span-4">
          <AiInsightsPanel insights={insights} />
        </div>
      </div>

      <ActivePromotionsTable
        promotions={promotions}
        searchQuery={searchQuery}
        onUpdateStatus={onUpdateStatus}
        onDeletePromotion={onDeletePromotion}
      />
    </div>
  )
}
