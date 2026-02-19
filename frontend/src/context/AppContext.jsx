import { createContext, useContext, useState, useCallback } from 'react'

const AppContext = createContext(null)

export function AppProvider({ children }) {
  // Shared analysis state – persists between Analysis config and Results page
  const [analysisResult, setAnalysisResult] = useState(null)
  const [analysisConfig, setAnalysisConfig] = useState({
    vendorIds: [],
    countryIds: [],
    useCaseIds: [],
  })

  const clearAnalysis = useCallback(() => {
    setAnalysisResult(null)
  }, [])

  return (
    <AppContext.Provider
      value={{
        analysisResult,
        setAnalysisResult,
        analysisConfig,
        setAnalysisConfig,
        clearAnalysis,
      }}
    >
      {children}
    </AppContext.Provider>
  )
}

export function useApp() {
  const ctx = useContext(AppContext)
  if (!ctx) throw new Error('useApp must be used within AppProvider')
  return ctx
}
