const SEVERITY = {
  high: 'bg-rose-100 text-rose-800',
  medium: 'bg-amber-100 text-amber-800',
  low: 'bg-slate-100 text-slate-700',
}

// The final report: duplicate reports merged into issues (Reporter), each replayed in a fresh browser
// (Reproducer). Confirmed issues first; issues that didn't happen again are listed as dropped.
export default function Report({ run }) {
  const s = run.summary
  const tokens = s.usage.input_tokens + s.usage.output_tokens
  const issues = s.issues ?? []
  const dropped = s.dropped ?? []

  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm">
      <h2 className="text-lg font-semibold text-slate-900">Report</h2>

      <dl className="mt-4 grid grid-cols-2 gap-3 sm:grid-cols-5">
        {[
          ['Confirmed issues', s.total_bugs],
          ['Bug reports merged', s.reports],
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
      <p className="mt-2 text-xs text-slate-500">
        {tokens.toLocaleString()} tokens{s.rounds > 1 && ' · re-planned once by the supervisor'} · saved as runs/{s.file}
      </p>

      {issues.length === 0 ? (
        <p className="mt-6 rounded-xl bg-emerald-50 p-4 text-emerald-800">
          No confirmed rule violations in the routes the agents tested.
        </p>
      ) : (
        <ul className="mt-6 space-y-3">
          {issues.map((issue) => (
            <li key={issue.id} className="rounded-xl border border-slate-200 p-4">
              <div className="flex items-start justify-between gap-3">
                <p className="font-medium text-slate-900">
                  <span className="mr-2 font-mono text-xs text-slate-400">{issue.id}</span>
                  {issue.bug}
                </p>
                <div className="flex shrink-0 gap-2">
                  {issue.reproduced && (
                    <span className="rounded-full bg-emerald-100 px-2.5 py-1 text-xs font-semibold text-emerald-800">
                      reproduced ✓
                    </span>
                  )}
                  {issue.reproduced === null && (
                    <span className="rounded-full bg-slate-100 px-2.5 py-1 text-xs font-semibold text-slate-600">
                      not replayed
                    </span>
                  )}
                  <span className={`rounded-full px-2.5 py-1 text-xs font-semibold uppercase ${SEVERITY[issue.severity] ?? SEVERITY.medium}`}>
                    {issue.severity}
                  </span>
                </div>
              </div>
              <p className="mt-2 text-sm text-slate-600">
                <span className="font-medium text-slate-700">Rule broken:</span> {issue.rule}
              </p>
              {issue.evidence.map((ev, i) => (
                <p key={i} className="mt-1 rounded-lg bg-slate-50 px-3 py-2 font-mono text-xs text-slate-700">
                  Evidence: {ev}
                </p>
              ))}
              {issue.replay_evidence?.length > 0 && (
                <p className="mt-1 rounded-lg bg-emerald-50 px-3 py-2 font-mono text-xs text-emerald-800">
                  Replay: {issue.replay_evidence[0]}
                </p>
              )}
              <p className="mt-1 text-xs text-slate-500">
                Found by {issue.found_by.join(', ')}
                {issue.reports > 1 && ` (${issue.reports} reports merged into one issue)`}
              </p>
            </li>
          ))}
        </ul>
      )}

      {dropped.length > 0 && (
        <div className="mt-6">
          <h3 className="text-sm font-semibold text-slate-700">Dropped: did not happen again when replayed</h3>
          <ul className="mt-2 space-y-1">
            {dropped.map((issue) => (
              <li key={issue.id} className="rounded-lg bg-amber-50 px-3 py-2 text-sm text-amber-800">
                {issue.bug}
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  )
}
