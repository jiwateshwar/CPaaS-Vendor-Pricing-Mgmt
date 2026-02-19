import { useState, useRef, useEffect } from 'react'

/**
 * A simple multi-select dropdown backed by a list of { id, label } options.
 * selectedIds: number[]
 * onChange: (ids: number[]) => void
 */
export default function MultiSelect({ options = [], selectedIds = [], onChange, placeholder = 'Select…' }) {
  const [open, setOpen] = useState(false)
  const ref = useRef(null)

  // Close on outside click
  useEffect(() => {
    const handler = (e) => { if (ref.current && !ref.current.contains(e.target)) setOpen(false) }
    document.addEventListener('mousedown', handler)
    return () => document.removeEventListener('mousedown', handler)
  }, [])

  const toggle = (id) => {
    if (selectedIds.includes(id)) {
      onChange(selectedIds.filter((x) => x !== id))
    } else {
      onChange([...selectedIds, id])
    }
  }

  const selectAll = () => onChange(options.map((o) => o.id))
  const clearAll = () => onChange([])

  const selectedLabels = options
    .filter((o) => selectedIds.includes(o.id))
    .map((o) => o.label)

  return (
    <div className="relative" ref={ref}>
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        className="w-full flex items-center justify-between px-3 py-2 text-sm border border-gray-300 rounded-lg bg-white hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-blue-500"
      >
        <span className="truncate text-left">
          {selectedIds.length === 0 ? (
            <span className="text-gray-400">{placeholder}</span>
          ) : selectedIds.length === options.length ? (
            <span className="font-medium">All ({options.length})</span>
          ) : (
            selectedLabels.slice(0, 2).join(', ') +
            (selectedLabels.length > 2 ? ` +${selectedLabels.length - 2}` : '')
          )}
        </span>
        <svg className={`w-4 h-4 text-gray-400 ml-2 flex-shrink-0 transition-transform ${open ? 'rotate-180' : ''}`} fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
        </svg>
      </button>

      {open && (
        <div className="absolute z-20 mt-1 w-full bg-white border border-gray-200 rounded-lg shadow-lg max-h-60 overflow-y-auto">
          {/* Controls */}
          <div className="flex items-center gap-2 px-3 py-2 border-b border-gray-100">
            <button type="button" onClick={selectAll} className="text-xs text-blue-600 hover:underline">
              Select all
            </button>
            <span className="text-gray-300">|</span>
            <button type="button" onClick={clearAll} className="text-xs text-gray-500 hover:underline">
              Clear
            </button>
          </div>

          {options.length === 0 ? (
            <p className="px-3 py-4 text-sm text-gray-400 text-center">No options</p>
          ) : (
            options.map((opt) => (
              <label
                key={opt.id}
                className="flex items-center gap-3 px-3 py-2 hover:bg-gray-50 cursor-pointer"
              >
                <input
                  type="checkbox"
                  checked={selectedIds.includes(opt.id)}
                  onChange={() => toggle(opt.id)}
                  className="rounded border-gray-300 text-blue-600 focus:ring-blue-500"
                />
                <span className="text-sm text-gray-700">{opt.label}</span>
              </label>
            ))
          )}
        </div>
      )}
    </div>
  )
}
