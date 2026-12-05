import { allBugs } from '../runState'

const SEVERITY = {
  high: 'bg-rose-100 text-rose-800',
  medium: 'bg-amber-100 text-amber-800',
  low: 'bg-slate-100 text-slate-700',
}

// The final report: every bug the Judge confirmed, with its rule and evidence, plus the run's cost.
export default function Report({ run }) {
  const bugs = allBugs(run)
  const s = run.summary
  const tokens = s.usage.input_tokens + s.usage.output_tokens

  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
      <h2 className="text-lg font-semibold text-slate-900">Report</h2>

      <dl className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-4">
        {[
          ['Bugs confirmed', s.total_bugs],
          ['Workers', s.workers],
          ['LLM calls', s.usage.llm_calls],
          ['Time', `${s.seconds}s`],
        ].map(([label, value]) => (
          <div key={label} className="rounded-xl bg-slate-50 p-3">
            <dt className="text-xs text-slate-500">{label}</dt>
            <dd className="text-xl font-semibold text-slate-900">{value}</dd>
          </div>
        ))}
      </dl>
      <p className="mt-2 text-xs text-slate-500">{tokens.toLocaleString()} tokens · saved as runs/{s.file}</p>

      {bugs.length === 0 ? (
        <p className="mt-6 rounded-xl bg-emerald-50 p-4 text-emerald-800">
          No rule was broken in the routes the agents tested.
        </p>
      ) : (
        <ul className="mt-6 space-y-3">
          {bugs.map((b, i) => (
            <li key={i} className="rounded-xl border border-slate-200 p-4">
              <div className="flex items-start justify-between gap-3">
                <p className="font-medium text-slate-900">{b.bug}</p>
                <span className={`shrink-0 rounded-full px-2.5 py-1 text-xs font-semibold uppercase ${SEVERITY[b.severity] ?? SEVERITY.medium}`}>
                  {b.severity}
                </span>
              </div>
              <p className="mt-2 text-sm text-slate-600">
                <span className="font-medium text-slate-700">Rule broken:</span> {b.rule}
              </p>
              <p className="mt-1 rounded-lg bg-slate-50 px-3 py-2 font-mono text-xs text-slate-700">
                Evidence: {b.evidence}
              </p>
              <p className="mt-1 text-xs text-slate-500">Found by {b.testCase}: {b.title}</p>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}
