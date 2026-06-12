import { useState } from 'react'
import AnalyticsPage from './pages/AnalyticsPage'
import CampaignsPage from './pages/CampaignsPage'
import LeadManagementPage from './pages/LeadManagementPage'
import BillingPage from './pages/BillingPage'

const NAV_ITEMS = [
  { id: 'analytics', label: 'Analytics', icon: '📊' },
  { id: 'campaigns', label: 'Campaigns', icon: '🎯' },
  { id: 'leads', label: 'Leads', icon: '👥' },
  { id: 'billing', label: 'Billing', icon: '💳' },
]

function App() {
  const [currentPage, setCurrentPage] = useState('analytics')

  return (
    <div className="min-h-screen bg-gray-950 text-gray-100">
      {/* Top Navigation */}
      <nav className="border-b border-gray-800 bg-gray-900/50 backdrop-blur-sm sticky top-0 z-50">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex items-center justify-between h-16">
            <div className="flex items-center gap-4">
              <div className="size-8 rounded-lg bg-gradient-to-br from-blue-500 to-purple-600 flex items-center justify-center text-white font-bold text-sm">
                AS
              </div>
              <span className="text-lg font-semibold hidden sm:inline">Autopilot Sales</span>
            </div>
            <div className="flex items-center gap-1 sm:gap-2">
              {NAV_ITEMS.map((item) => (
                <button
                  key={item.id}
                  onClick={() => setCurrentPage(item.id)}
                  className={`flex items-center gap-1.5 px-3 py-2 rounded-lg text-sm font-medium transition-all ${
                    currentPage === item.id
                      ? 'bg-blue-600/20 text-blue-400 border border-blue-500/20'
                      : 'text-gray-400 hover:text-gray-200 hover:bg-gray-800'
                  }`}
                >
                  <span className="hidden sm:inline">{item.icon}</span>
                  {item.label}
                </button>
              ))}
            </div>
          </div>
        </div>
      </nav>

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-6">
        {currentPage === 'analytics' && <AnalyticsPage />}
        {currentPage === 'campaigns' && <CampaignsPage />}
        {currentPage === 'leads' && <LeadManagementPage />}
        {currentPage === 'billing' && <BillingPage />}
      </main>
    </div>
  )
}

export default App