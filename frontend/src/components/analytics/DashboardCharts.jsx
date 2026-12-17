import { useMemo, useState } from 'react'
import { PlotlyChart } from './PlotlyChart'

const CATEGORY_COLORS = ['#4f46e5', '#10b981', '#0ea5e9', '#f59e0b', '#64748b']

function ChartCard({ title, subtitle, action = null, children }) {
  return (
    <section className="rounded-xl border border-slate-200/90 bg-white p-5 shadow-xs sm:p-6">
      <div className="mb-3 flex flex-wrap items-start justify-between gap-2">
        <div>
          <h2 className="text-base font-semibold text-slate-900">{title}</h2>
          <p className="mt-0.5 text-xs text-slate-500">{subtitle}</p>
        </div>
        {action}
      </div>
      {children}
    </section>
  )
}

/**
 * Four interactive Plotly visualizations for the RetailAI dashboard.
 */
export function DashboardCharts({ charts }) {
  const [productMetric, setProductMetric] = useState('units')

  const monthlyData = useMemo(() => {
    const monthly = charts?.monthlySales
    if (!monthly) return []
    const totals = monthly.baseline.map((b, idx) => b + monthly.promotional[idx])
    return [
      {
        x: monthly.months,
        y: totals,
        name: 'Total Sales ($K)',
        type: 'scatter',
        mode: 'lines+markers',
        line: { color: '#4f46e5', width: 2.5, shape: 'spline' },
        marker: { size: 6, color: '#4f46e5' },
        fill: 'tozeroy',
        fillcolor: 'rgba(79, 70, 229, 0.08)',
      },
      {
        x: monthly.months,
        y: monthly.baseline,
        name: 'Baseline ($K)',
        type: 'scatter',
        mode: 'lines',
        line: { color: '#94a3b8', width: 2, dash: 'dot', shape: 'spline' },
      },
      {
        x: monthly.months,
        y: monthly.promotional,
        name: 'Promo Lift ($K)',
        type: 'scatter',
        mode: 'lines+markers',
        line: { color: '#10b981', width: 2, shape: 'spline' },
        marker: { size: 5, color: '#10b981' },
      },
    ]
  }, [charts?.monthlySales])

  const categoryData = useMemo(() => {
    const cat = charts?.revenueByCategory
    if (!cat) return []
    return [
      {
        labels: cat.categories,
        values: cat.revenue,
        type: 'pie',
        hole: 0.56,
        marker: { colors: CATEGORY_COLORS },
        textinfo: 'percent',
        textfont: { size: 11, color: '#ffffff' },
        hovertemplate: '<b>%{label}</b><br>Revenue: $%{value}K (%{percent})<extra></extra>',
      },
    ]
  }, [charts?.revenueByCategory])

  const topProductsData = useMemo(() => {
    const top = charts?.topProducts
    if (!top) return []
    const products = [...top.products].reverse()
    const values = [...top[productMetric]].reverse()
    const isUnits = productMetric === 'units'
    return [
      {
        x: values,
        y: products,
        type: 'bar',
        orientation: 'h',
        marker: {
          color: isUnits ? '#4f46e5' : '#0ea5e9',
          borderRadius: 4,
        },
        hovertemplate: isUnits
          ? '<b>%{y}</b><br>Units Sold: %{x:,}<extra></extra>'
          : '<b>%{y}</b><br>Revenue: $%{x}K<extra></extra>',
      },
    ]
  }, [charts?.topProducts, productMetric])

  const inventoryData = useMemo(() => {
    const inv = charts?.inventoryOverview
    if (!inv) return []
    return [
      {
        x: inv.categories,
        y: inv.available,
        name: 'Available Units',
        type: 'bar',
        marker: { color: '#10b981' },
        hovertemplate: '<b>%{x}</b><br>Available: %{y:,} units<extra></extra>',
      },
      {
        x: inv.categories,
        y: inv.safetyTarget,
        name: 'Safety Target',
        type: 'bar',
        marker: { color: '#cbd5e1' },
        hovertemplate: '<b>%{x}</b><br>Safety Target: %{y:,} units<extra></extra>',
      },
    ]
  }, [charts?.inventoryOverview])

  if (!charts) return null

  return (
    <section
      aria-label="Interactive analytics charts"
      className="grid grid-cols-1 gap-6 lg:grid-cols-2"
    >
      <ChartCard
        title="Monthly Sales Trends"
        subtitle="Total, baseline, and promotional sales across 12 months ($K)"
      >
        <PlotlyChart
          data={monthlyData}
          height={300}
          layout={{
            hovermode: 'x unified',
            margin: { t: 12, r: 16, b: 36, l: 44 },
            legend: { orientation: 'h', y: 1.14, x: 0 },
            yaxis: { tickprefix: '$' },
          }}
        />
      </ChartCard>

      <ChartCard
        title="Revenue by Product Category"
        subtitle="Q4 promotional cycle revenue distribution ($K)"
      >
        <PlotlyChart
          data={categoryData}
          height={300}
          layout={{
            margin: { t: 12, r: 16, b: 16, l: 16 },
            legend: { orientation: 'v', x: 0.95, y: 0.5 },
          }}
        />
      </ChartCard>

      <ChartCard
        title="Top-Selling Products"
        subtitle="Ranked SKU performance across active retail stores"
        action={
          <div className="inline-flex rounded-lg border border-slate-200 bg-slate-50 p-0.5">
            {[
              { id: 'units', label: 'Units' },
              { id: 'revenue', label: 'Revenue' },
            ].map((opt) => (
              <button
                key={opt.id}
                type="button"
                onClick={() => setProductMetric(opt.id)}
                className={`rounded-md px-2.5 py-1 text-xs font-medium transition-colors ${
                  productMetric === opt.id
                    ? 'bg-white text-slate-900 shadow-xs'
                    : 'text-slate-600 hover:text-slate-900'
                }`}
              >
                {opt.label}
              </button>
            ))}
          </div>
        }
      >
        <PlotlyChart
          data={topProductsData}
          height={300}
          layout={{
            margin: { t: 10, r: 20, b: 34, l: 145 },
            xaxis:
              productMetric === 'revenue'
                ? { tickprefix: '$', ticksuffix: 'K' }
                : {},
            yaxis: { automargin: true },
          }}
        />
      </ChartCard>

      <ChartCard
        title="Inventory Overview"
        subtitle="Available distribution center stock vs. safety buffer by category"
      >
        <PlotlyChart
          data={inventoryData}
          height={300}
          layout={{
            barmode: 'group',
            margin: { t: 12, r: 16, b: 40, l: 52 },
            legend: { orientation: 'h', y: 1.14, x: 0 },
          }}
        />
      </ChartCard>
    </section>
  )
}
