import { useState } from 'react'

const BADGES = {
  waiting: 'bg-slate-100 text-slate-600',
  running: 'bg-indigo-100 text-indigo-700',
  incomplete: 'bg-amber-100 text-amber-800',
  pass: 'bg-emerald-100 text-emerald-800',
  fail: 'bg-rose-100 text-rose-800',
  'not proven': 'bg-amber-100 text-amber-800',
}

const ACTION_ICONS = { click: '👆', fill: '⌨️', report: '🚩', done: '🏁' }

// One test case and its Worker: the plan, each step it took, and the Judge's verdict.
export default function WorkerCard({ testCase, worker, maxSteps }) {
  const [open, setOpen] = useState(false)
  const steps = worker?.steps ?? []
  const verdict = worker?.verdict ?? 'waiting'
  const last = steps[steps.length - 1]

  return (
    <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">
            {testCase.id}
            {testCase.persona && (
              <span className="ml-2 rounded-full bg-violet-100 px-2 py-0.5 normal-case tracking-normal text-violet-700">
                {testCase.persona} user
              </span>
            )}
          </p>
          <h3 className="font-medium text-slate-900">{testCase.title}</h3>
        </div>
        <span className={`shrink-0 rounded-full px-2.5 py-1 text-xs font-semibold uppercase ${BADGES[verdict] ?? BADGES.waiting}`}>
          {verdict}
        </span>
      </div>

      <div className="mt-3 h-1.5 w-full rounded-full bg-slate-100">
        <div
          className="h-1.5 rounded-full bg-indigo-500 transition-all"
          style={{ width: `${Math.min(100, (steps.length / maxSteps) * 100)}%` }}
        />
      </div>
      <p className="mt-1 text-xs text-slate-500">
        {steps.length} / {maxSteps} steps
        {verdict === 'running' && last && <> · now: {ACTION_ICONS[last.action] ?? ''} {last.action} {last.target}</>}
      </p>

      {worker?.summary && <p className="mt-2 text-sm text-slate-700">{worker.summary}</p>}

      {worker?.bugs?.length > 0 && (
        <p className="mt-2 text-sm font-medium text-rose-700">
          {worker.bugs.length} bug{worker.bugs.length > 1 ? 's' : ''} confirmed by the Judge
          {worker.suspicions > 0 && <span className="font-normal text-slate-500"> (Worker flagged {worker.suspicions})</span>}
        </p>
      )}
      {worker?.rejected?.length > 0 && (
        <p className="mt-1 text-xs text-slate-500">{worker.rejected.length} claim(s) rejected: evidence did not check out</p>
      )}

      <button onClick={() => setOpen(!open)} className="mt-3 text-sm font-medium text-indigo-600 hover:text-indigo-800">
        {open ? 'Hide details' : 'Show plan and steps'}
      </button>

      {open && (
        <div className="mt-3 space-y-3 border-t border-slate-100 pt-3 text-sm">
          <div>
            <p className="font-medium text-slate-700">Rule tested</p>
            <p className="text-slate-600">{testCase.rule}</p>
          </div>
          <div>
            <p className="font-medium text-slate-700">Plan</p>
            <p className="whitespace-pre-line text-slate-600">{testCase.goal}</p>
          </div>
          {steps.length > 0 && (
            <ol className="space-y-1.5">
              {steps.map((s) => (
                <li key={s.step} className="rounded-lg bg-slate-50 px-3 py-2">
                  <span className="font-mono text-xs text-slate-500">#{s.step}</span>{' '}
                  <span className="font-medium text-slate-800">
                    {ACTION_ICONS[s.action] ?? ''} {s.action} {s.target}
                    {s.value && <span className="font-mono text-slate-500"> = "{s.value}"</span>}
                  </span>
                  {s.thought && <p className="mt-0.5 text-xs text-slate-500">{s.thought}</p>}
                </li>
              ))}
            </ol>
          )}
          {worker?.rejected?.map((r, i) => (
            <p key={i} className="rounded-lg bg-amber-50 px-3 py-2 text-xs text-amber-800">
              Rejected: {r.bug || 'claim'} ({r.reason})
            </p>
          ))}
        </div>
      )}
    </div>
  )
}
