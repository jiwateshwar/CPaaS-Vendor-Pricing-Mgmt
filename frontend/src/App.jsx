import { Routes, Route, Navigate } from 'react-router-dom'
import Layout from './components/Layout'
import Dashboard from './pages/Dashboard'
import VendorManagement from './pages/VendorManagement'
import UploadQuotes from './pages/UploadQuotes'
import CountryMapping from './pages/CountryMapping'
import Analysis from './pages/Analysis'
import Results from './pages/Results'

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Layout />}>
        <Route index element={<Navigate to="/dashboard" replace />} />
        <Route path="dashboard" element={<Dashboard />} />
        <Route path="vendors" element={<VendorManagement />} />
        <Route path="upload" element={<UploadQuotes />} />
        <Route path="countries" element={<CountryMapping />} />
        <Route path="analysis" element={<Analysis />} />
        <Route path="results" element={<Results />} />
      </Route>
    </Routes>
  )
}
