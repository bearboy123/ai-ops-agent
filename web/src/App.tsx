import { useState } from 'react'
import { History } from './pages/History'
import { Investigate } from './pages/Investigate'
import { Report } from './pages/Report'

type View = 'investigate' | 'history' | 'report'

export function App() {
  const [view, setView] = useState<View>('investigate')
  const [activeReportId, setActiveReportId] = useState<string | null>(null)

  function openReport(reportId: string) {
    setActiveReportId(reportId)
    setView('report')
  }

  function goInvestigate() {
    setActiveReportId(null)
    setView('investigate')
  }

  function goHistory() {
    setActiveReportId(null)
    setView('history')
  }

  return (
    <div className="app-shell">
      <header className="app-header">
        <div className="header-inner">
          <div className="brand">
            <span className="brand-dot" aria-hidden="true" />
            <span className="brand-name">AI Ops Agent</span>
          </div>
          <nav className="app-nav" aria-label="Primary">
            <button
              type="button"
              className={`nav-link ${view === 'investigate' ? 'nav-active' : ''}`}
              onClick={goInvestigate}
            >
              Investigate
            </button>
            <button
              type="button"
              className={`nav-link ${view === 'history' ? 'nav-active' : ''}`}
              onClick={goHistory}
            >
              History
            </button>
          </nav>
        </div>
      </header>

      <main className="app-main">
        {view === 'report' && activeReportId ? (
          <Report reportId={activeReportId} onBack={goInvestigate} />
        ) : view === 'history' ? (
          <History onSelectReport={openReport} onNewInvestigation={goInvestigate} />
        ) : (
          <Investigate onReportCreated={openReport} />
        )}
      </main>
    </div>
  )
}

export default App
