import { useCallback, useEffect, useState } from 'react'
import { AiInsightsPanel } from './components/ai-assistant/AiInsightsPanel'
import { DemandForecastingView } from './components/analytics/DemandForecastingView'
import { InventoryAnalysisView } from './components/analytics/InventoryAnalysisView'
import { DataSectionView } from './components/common/DataSectionView'
import { Sidebar } from './components/common/Sidebar'
import { TopNavbar } from './components/common/TopNavbar'
import { ActivePromotionsTable } from './components/promotions/ActivePromotionsTable'
import { CustomerSegmentationView } from './components/promotions/CustomerSegmentationView'
import { NewPromotionModal } from './components/promotions/NewPromotionModal'
import { PromoOptimizerView } from './components/promotions/PromoOptimizerView'
import { RecommendationsView } from './components/promotions/RecommendationsView'
import { DashboardPage } from './pages/DashboardPage'
import { LoginPage } from './pages/LoginPage'
import { apiClient, getStoredToken, setStoredToken } from './services/apiClient'
import { getNavItemById } from './utils/navigation'

function renderSectionView({
  navItem,
  dashboardData,
  searchQuery,
  onSearchChange,
  onCreatePromotion,
  onUpdateStatus,
  onDeletePromotion,
}) {
  if (navItem.id === 'dashboard') {
    return (
      <DashboardPage
        kpis={dashboardData.kpis}
        charts={dashboardData.charts}
        weeklySeries={dashboardData.weeklySeries}
        insights={dashboardData.insights}
        promotions={dashboardData.promotions}
        searchQuery={searchQuery}
        onSearchChange={onSearchChange}
        onUpdateStatus={onUpdateStatus}
        onDeletePromotion={onDeletePromotion}
      />
    )
  }

  if (navItem.id === 'customer-segmentation') {
    return (
      <CustomerSegmentationView
        navItem={navItem}
        searchQuery={searchQuery}
      />
    )
  }

  if (navItem.id === 'product-recommendations') {
    return (
      <RecommendationsView
        navItem={navItem}
        searchQuery={searchQuery}
        onCreateDraft={onCreatePromotion}
      />
    )
  }

  if (navItem.id === 'promotion-optimization') {
    return (
      <PromoOptimizerView
        navItem={navItem}
        onCreateDraft={onCreatePromotion}
      />
    )
  }

  if (navItem.id === 'ai-insights') {
    return (
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">
            {navItem.label}
          </h1>
          <p className="mt-1 text-sm text-slate-500">{navItem.description}</p>
        </div>
        <AiInsightsPanel insights={dashboardData.insights} />
      </div>
    )
  }

  if (navItem.id === 'campaign-management') {
    return (
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">
            {navItem.label}
          </h1>
          <p className="mt-1 text-sm text-slate-500">{navItem.description}</p>
        </div>
        <ActivePromotionsTable
          promotions={dashboardData.promotions}
          searchQuery={searchQuery}
          onUpdateStatus={onUpdateStatus}
          onDeletePromotion={onDeletePromotion}
        />
      </div>
    )
  }

  if (navItem.id === 'inventory-management') {
    return (
      <InventoryAnalysisView
        navItem={navItem}
        searchQuery={searchQuery}
      />
    )
  }

  if (navItem.id === 'demand-forecasting') {
    return <DemandForecastingView navItem={navItem} />
  }

  return (
    <DataSectionView
      navItem={navItem}
      searchQuery={searchQuery}
    />
  )
}

function App() {
  const [activeNav, setActiveNav] = useState('dashboard')
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false)
  const [searchQuery, setSearchQuery] = useState('')
  const [modalOpen, setModalOpen] = useState(false)
  const [user, setUser] = useState(null)
  const [authReady, setAuthReady] = useState(false)
  const [apiHealth, setApiHealth] = useState(null)
  const [apiError, setApiError] = useState('')
  const [loading, setLoading] = useState(false)
  const [dashboardData, setDashboardData] = useState({
    kpis: [],
    charts: null,
    weeklySeries: [],
    insights: [],
    promotions: [],
  })

  const loadDashboard = useCallback(async () => {
    setLoading(true)
    setApiError('')
    try {
      const [health, dashboard] = await Promise.all([
        apiClient.getHealth(),
        apiClient.getDashboard(),
      ])
      setApiHealth(health)
      setDashboardData(dashboard)
    } catch (err) {
      setApiHealth(null)
      setApiError(
        err.message ||
          'Unable to reach FastAPI backend. Ensure uvicorn is running on port 8000.',
      )
    } finally {
      setLoading(false)
    }
  }, [])

  useEffect(() => {
    let cancelled = false

    async function bootstrapSession() {
      try {
        const health = await apiClient.getHealth()
        if (!cancelled) setApiHealth(health)
      } catch {
        if (!cancelled) setApiHealth(null)
      }

      if (getStoredToken()) {
        try {
          const profile = await apiClient.getCurrentUser()
          if (!cancelled) setUser(profile)
        } catch {
          setStoredToken(null)
        }
      }
      if (!cancelled) setAuthReady(true)
    }

    bootstrapSession()
    return () => {
      cancelled = true
    }
  }, [])

  useEffect(() => {
    if (user) {
      loadDashboard()
    }
  }, [user, loadDashboard])

  const handleLoginSuccess = (authenticatedUser) => {
    setUser(authenticatedUser)
    setActiveNav('dashboard')
  }

  const handleLogout = async () => {
    await apiClient.logout()
    setUser(null)
  }

  const handleCreatePromotion = async (payload) => {
    await apiClient.createPromotion(payload)
    await loadDashboard()
  }

  const handleUpdateStatus = async (id, status) => {
    await apiClient.updatePromotionStatus(id, status)
    await loadDashboard()
  }

  const handleDeletePromotion = async (id) => {
    await apiClient.deletePromotion(id)
    await loadDashboard()
  }

  if (!authReady) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-slate-50 text-sm text-slate-500">
        Initializing RetailAI workspace...
      </div>
    )
  }

  if (!user) {
    return <LoginPage onLoginSuccess={handleLoginSuccess} apiHealth={apiHealth} />
  }

  const currentNavItem = getNavItemById(activeNav)

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      <Sidebar
        activeNav={activeNav}
        onSelectNav={setActiveNav}
        apiHealth={apiHealth}
        mobileOpen={mobileMenuOpen}
        onCloseMobile={() => setMobileMenuOpen(false)}
      />

      <div className="flex min-h-screen flex-col lg:pl-64">
        <TopNavbar
          title={currentNavItem.label}
          user={user}
          searchQuery={searchQuery}
          onSearchChange={setSearchQuery}
          onOpenMobileMenu={() => setMobileMenuOpen(true)}
          onNewPromotion={() => setModalOpen(true)}
          onLogout={handleLogout}
        />

        <main className="mx-auto w-full max-w-7xl flex-1 px-4 py-6 sm:px-6 lg:px-8">
          {apiError && (
            <div className="mb-6 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-700">
              <span>{apiError}</span>
              <button
                type="button"
                onClick={loadDashboard}
                className="rounded-lg bg-rose-600 px-3 py-1 text-xs font-medium text-white hover:bg-rose-700"
              >
                Retry Connection
              </button>
            </div>
          )}

          {loading ? (
            <div className="rounded-xl border border-slate-200 bg-white p-10 text-center text-sm text-slate-500">
              Loading RetailAI dashboard...
            </div>
          ) : (
            renderSectionView({
              navItem: currentNavItem,
              dashboardData,
              searchQuery,
              onSearchChange: setSearchQuery,
              onCreatePromotion: handleCreatePromotion,
              onUpdateStatus: handleUpdateStatus,
              onDeletePromotion: handleDeletePromotion,
            })
          )}
        </main>
      </div>

      <NewPromotionModal
        isOpen={modalOpen}
        onClose={() => setModalOpen(false)}
        onCreate={handleCreatePromotion}
      />
    </div>
  )
}

export default App
