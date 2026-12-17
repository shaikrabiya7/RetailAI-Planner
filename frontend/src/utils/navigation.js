import {
  ChartBarIcon,
  DashboardIcon,
  GlobeIcon,
  PackageIcon,
  ShieldAlertIcon,
  ShoppingBagIcon,
  SlidersIcon,
  SparklesIcon,
  TagIcon,
  UsersIcon,
} from '../components/common/Icons'

/**
 * Ten primary navigation items shared between the sidebar, top bar, and page router.
 */
export const NAV_ITEMS = [
  {
    id: 'dashboard',
    label: 'Dashboard',
    description: 'Executive overview of active promotions, uplift, and margin health.',
    icon: DashboardIcon,
  },
  {
    id: 'customer-segmentation',
    label: 'Customer Segmentation',
    description: 'Analyze shopper cohorts, price sensitivity, and promotional responsiveness.',
    icon: UsersIcon,
  },
  {
    id: 'product-recommendations',
    label: 'Product Recommendations',
    description: 'Discover high-affinity SKU pairs and AI-curated cross-sell bundles.',
    icon: ShoppingBagIcon,
  },
  {
    id: 'inventory-management',
    label: 'Inventory Management',
    description: 'Track stock cover, replenishment buffers, and promo readiness across DCs.',
    icon: PackageIcon,
  },
  {
    id: 'demand-forecasting',
    label: 'Demand Forecasting',
    description: 'Compare baseline demand curves against promotional volume lift.',
    icon: ChartBarIcon,
  },
  {
    id: 'promotion-optimization',
    label: 'Promotion Optimization',
    description: 'Simulate discount depth, elasticity trade-offs, and margin guardrails.',
    icon: SlidersIcon,
  },
  {
    id: 'campaign-performance-risk',
    label: 'Campaign Performance & Risk',
    description: 'Monitor campaign ROI alongside cannibalization, margin, and stockout risks.',
    icon: ShieldAlertIcon,
  },
  {
    id: 'regional-analysis',
    label: 'Regional Analysis',
    description: 'Compare promotional uplift, store coverage, and margins across regions.',
    icon: GlobeIcon,
  },
  {
    id: 'ai-insights',
    label: 'AI Insights',
    description: 'Review automated promotion recommendations and scenario actions.',
    icon: SparklesIcon,
    badge: 'AI',
  },
  {
    id: 'campaign-management',
    label: 'Campaign Management',
    description: 'Manage live, scheduled, and draft retail campaigns across channels.',
    icon: TagIcon,
  },
]

export function getNavItemById(id) {
  return NAV_ITEMS.find((item) => item.id === id) ?? NAV_ITEMS[0]
}
