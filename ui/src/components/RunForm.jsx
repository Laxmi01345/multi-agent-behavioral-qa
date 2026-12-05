import { useState } from 'react'

// The form: website address + rules (the spec). Rules are one per line.
export default function RunForm({ presets, disabled, onStart }) {
  const [url, setUrl] = useState('')
  const [rulesText, setRulesText] = useState('')
  const [allowed, setAllowed] = useState(false)

  const rules = rulesText.split('\n').map((r) => r.trim()).filter(Boolean)
  const canStart = !disabled && url.trim() && rules.length > 0 && allowed

  function applyPreset(p) {
    setUrl(p.url)
    setRulesText(p.rules.join('\n'))
  }

  return (
    <form
      className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm"
      onSubmit={(e) => {
        e.preventDefault()
        if (canStart) onStart(url.trim(), rules)
      }}
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <h2 className="text-lg font-semibold text-slate-900">New test run</h2>
        {presets.length > 0 && (
          <div className="flex flex-wrap items-center gap-2 text-sm">
            <span className="text-slate-500">Examples:</span>
            {presets.map((p) => (
              <button
                key={p.name}
                type="button"
                onClick={() => applyPreset(p)}
                disabled={disabled}
                className="rounded-full border border-slate-300 px-3 py-1 text-slate-700 hover:bg-slate-100 disabled:opacity-50"
              >
                {p.name}
              </button>
            ))}
          </div>
        )}
      </div>

      <label className="mt-5 block text-sm font-medium text-slate-700" htmlFor="url">Website address</label>
      <input
        id="url"
        type="url"
        placeholder="https://your-site.example.com"
        value={url}
        onChange={(e) => setUrl(e.target.value)}
        disabled={disabled}
        className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-slate-900 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200"
      />
      <p className="mt-1 text-xs text-slate-500">The agents may visit only this website's domain.</p>

      <label className="mt-5 block text-sm font-medium text-slate-700" htmlFor="rules">
        Rules: how the site should behave (one per line)
      </label>
      <textarea
        id="rules"
        rows={5}
        placeholder={'The cart total equals the sum of price x quantity.\nCheckout must not accept an order without an email.'}
        value={rulesText}
        onChange={(e) => setRulesText(e.target.value)}
        disabled={disabled}
        className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 font-mono text-sm text-slate-900 focus:border-indigo-500 focus:outline-none focus:ring-2 focus:ring-indigo-200"
      />
      <p className="mt-1 text-xs text-slate-500">
        {rules.length} rule{rules.length === 1 ? '' : 's'}. Without rules, the agents can't tell a bug from a feature.
      </p>

      <label className="mt-5 flex items-start gap-2 text-sm text-slate-700">
        <input
          type="checkbox"
          checked={allowed}
          onChange={(e) => setAllowed(e.target.checked)}
          disabled={disabled}
          className="mt-0.5 h-4 w-4 accent-indigo-600"
        />
        I own this website or it is a practice site made for testing. The agents use fake data only.
      </label>

      <button
        type="submit"
        disabled={!canStart}
        className="mt-6 w-full rounded-lg bg-indigo-600 px-4 py-2.5 font-medium text-white hover:bg-indigo-700 disabled:cursor-not-allowed disabled:bg-slate-300"
      >
        {disabled ? 'Run in progress…' : 'Start testing'}
      </button>
    </form>
  )
}
