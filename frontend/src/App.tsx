import { Route, Routes } from 'react-router-dom'

import Layout from '@/components/Layout'
import AlertsPage from '@/pages/AlertsPage'
import BacktestingPage from '@/pages/BacktestingPage'
import ConfigPage from '@/pages/ConfigPage'
import HistoryPage from '@/pages/HistoryPage'
import IntegrationsPage from '@/pages/IntegrationsPage'
import LogsPage from '@/pages/LogsPage'
import MLPage from '@/pages/MLPage'
import OverviewPage from '@/pages/OverviewPage'
import PaperTradingPage from '@/pages/PaperTradingPage'
import PositionsPage from '@/pages/PositionsPage'
import RankingPage from '@/pages/RankingPage'
import RobotsPage from '@/pages/RobotsPage'
import SecurityPage from '@/pages/SecurityPage'
import SmartMoneyPage from '@/pages/SmartMoneyPage'
import TokenDetailPage from '@/pages/TokenDetailPage'
import TokenListPage from '@/pages/TokenListPage'
import WalletsPage from '@/pages/WalletsPage'

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route index element={<OverviewPage />} />
        <Route path="scanner" element={<TokenListPage mode="opportunities" />} />
        <Route path="novos" element={<TokenListPage mode="new" />} />
        <Route path="trending" element={<TokenListPage mode="trending" />} />
        <Route path="acumulacao" element={<TokenListPage mode="accumulation" />} />
        <Route path="momentum" element={<TokenListPage mode="momentum" />} />
        <Route path="reversao" element={<TokenListPage mode="reversal" />} />
        <Route path="smart-money" element={<SmartMoneyPage />} />
        <Route path="whales" element={<WalletsPage mode="whales" />} />
        <Route path="carteiras" element={<WalletsPage mode="all" />} />
        <Route path="seguranca" element={<SecurityPage />} />
        <Route path="paper-trading" element={<PaperTradingPage />} />
        <Route path="robos" element={<RobotsPage />} />
        <Route path="posicoes" element={<PositionsPage />} />
        <Route path="historico" element={<HistoryPage />} />
        <Route path="backtesting" element={<BacktestingPage />} />
        <Route path="machine-learning" element={<MLPage />} />
        <Route path="ranking" element={<RankingPage />} />
        <Route path="alertas" element={<AlertsPage />} />
        <Route path="configuracoes" element={<ConfigPage />} />
        <Route path="integracoes" element={<IntegrationsPage />} />
        <Route path="logs" element={<LogsPage />} />
        <Route path="token/:id" element={<TokenDetailPage />} />
      </Route>
    </Routes>
  )
}
