import { useState } from 'react'
import { CloseIcon } from '../common/Icons'

const CATEGORIES = ['Beverages', 'Snacks', 'Dairy & Chilled', 'Bakery', 'Pantry']

/**
 * Modal dialog for creating and persisting a new draft promotion in FastAPI.
 */
export function NewPromotionModal({ isOpen, onClose, onCreate }) {
  const [name, setName] = useState('')
  const [category, setCategory] = useState(CATEGORIES[0])
  const [mechanic, setMechanic] = useState('15% Off')
  const [windowLabel, setWindowLabel] = useState('Dec 20 – Dec 27')
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')

  if (!isOpen) return null

  const handleSubmit = async (e) => {
    e.preventDefault()
    const trimmed = name.trim()
    if (!trimmed) return

    setSaving(true)
    setError('')
    try {
      await onCreate({
        name: trimmed,
        category,
        mechanic: mechanic.trim() || '15% Off',
        window: windowLabel.trim() || 'TBD',
        lift: '+12.4%',
        margin: '30.5%',
        status: 'Draft',
      })
      setName('')
      onClose()
    } catch (err) {
      setError(err.message || 'Could not save promotion.')
    } finally {
      setSaving(false)
    }
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center p-4"
      role="dialog"
      aria-modal="true"
      aria-labelledby="new-promo-title"
    >
      <div
        className="fixed inset-0 bg-slate-900/40 backdrop-blur-[1px]"
        onClick={onClose}
      />
      <div className="relative z-10 w-full max-w-md rounded-2xl border border-slate-200 bg-white p-6 shadow-xl">
        <div className="flex items-center justify-between">
          <h2
            id="new-promo-title"
            className="text-lg font-semibold text-slate-900"
          >
            Create Promotion Draft
          </h2>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
            aria-label="Close modal"
          >
            <CloseIcon className="h-5 w-5" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="mt-4 space-y-4">
          {error && (
            <p className="rounded-lg bg-rose-50 px-3 py-2 text-xs font-medium text-rose-700">
              {error}
            </p>
          )}

          <div>
            <label
              htmlFor="promo-name"
              className="block text-xs font-medium text-slate-700"
            >
              Campaign Name
            </label>
            <input
              id="promo-name"
              type="text"
              required
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="e.g. New Year Sparkling Bundle"
              className="mt-1.5 w-full rounded-lg border border-slate-200 px-3 py-2 text-sm text-slate-900 placeholder:text-slate-400 focus:border-indigo-500 focus:ring-2 focus:ring-indigo-500/20 focus:outline-none"
            />
          </div>

          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
            <div>
              <label
                htmlFor="promo-category"
                className="block text-xs font-medium text-slate-700"
              >
                Category
              </label>
              <select
                id="promo-category"
                value={category}
                onChange={(e) => setCategory(e.target.value)}
                className="mt-1.5 w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm text-slate-900 focus:border-indigo-500 focus:ring-2 focus:ring-indigo-500/20 focus:outline-none"
              >
                {CATEGORIES.map((item) => (
                  <option key={item} value={item}>
                    {item}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label
                htmlFor="promo-mechanic"
                className="block text-xs font-medium text-slate-700"
              >
                Discount Mechanic
              </label>
              <input
                id="promo-mechanic"
                type="text"
                value={mechanic}
                onChange={(e) => setMechanic(e.target.value)}
                className="mt-1.5 w-full rounded-lg border border-slate-200 px-3 py-2 text-sm text-slate-900 focus:border-indigo-500 focus:ring-2 focus:ring-indigo-500/20 focus:outline-none"
              />
            </div>
          </div>

          <div>
            <label
              htmlFor="promo-window"
              className="block text-xs font-medium text-slate-700"
            >
              Promotional Window
            </label>
            <input
              id="promo-window"
              type="text"
              value={windowLabel}
              onChange={(e) => setWindowLabel(e.target.value)}
              className="mt-1.5 w-full rounded-lg border border-slate-200 px-3 py-2 text-sm text-slate-900 focus:border-indigo-500 focus:ring-2 focus:ring-indigo-500/20 focus:outline-none"
            />
          </div>

          <div className="flex justify-end gap-2.5 pt-2">
            <button
              type="button"
              onClick={onClose}
              className="rounded-lg border border-slate-200 bg-white px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={saving}
              className="rounded-lg bg-indigo-600 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-700 disabled:opacity-60"
            >
              {saving ? 'Saving...' : 'Save Draft'}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
