import { useEffect, useRef } from 'react'
import Plotly from 'plotly.js-dist-min'

const BASE_LAYOUT = {
  autosize: true,
  paper_bgcolor: 'rgba(0,0,0,0)',
  plot_bgcolor: 'rgba(0,0,0,0)',
  font: {
    family: 'Inter, ui-sans-serif, system-ui, -apple-system, sans-serif',
    color: '#475569',
    size: 12,
  },
  hoverlabel: {
    bgcolor: '#0f172a',
    bordercolor: '#0f172a',
    font: { color: '#ffffff', size: 12 },
  },
}

const DEFAULT_CONFIG = {
  responsive: true,
  displaylogo: false,
  modeBarButtonsToRemove: ['lasso2d', 'select2d', 'autoScale2d'],
}

/**
 * Responsive React wrapper around plotly.js-dist-min with ResizeObserver support.
 */
export function PlotlyChart({ data, layout = {}, height = 300 }) {
  const containerRef = useRef(null)

  useEffect(() => {
    const el = containerRef.current
    if (!el) return undefined

    const mergedLayout = {
      ...BASE_LAYOUT,
      height,
      ...layout,
      xaxis: {
        gridcolor: '#f1f5f9',
        zerolinecolor: '#e2e8f0',
        tickfont: { color: '#64748b', size: 11 },
        ...(layout.xaxis ?? {}),
      },
      yaxis: {
        gridcolor: '#f1f5f9',
        zerolinecolor: '#e2e8f0',
        tickfont: { color: '#64748b', size: 11 },
        ...(layout.yaxis ?? {}),
      },
    }

    Plotly.react(el, data, mergedLayout, DEFAULT_CONFIG)

    const observer = new ResizeObserver(() => {
      if (el) Plotly.Plots.resize(el)
    })
    observer.observe(el)

    return () => {
      observer.disconnect()
      Plotly.purge(el)
    }
  }, [data, layout, height])

  return <div ref={containerRef} className="w-full" />
}
