import { STAGES } from '../runState'

const LABELS = {
  mapper: 'Mapper', planner: 'Planner', workers: 'Workers', judge: 'Judge', reproducer: 'Reproducer', done: 'Report',
}
const HINTS = {
  mapper: 'explores pages',
  planner: 'writes test cases',
  workers: 'test like users',
  judge: 'checks evidence',
  reproducer: 'replays bugs',
  done: 'final bugs',
}

// The stages of a run, with the current one highlighted.
export default function StageBar({ stage, text, failed }) {
  const current = STAGES.indexOf(stage)
  return (
    <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
      <ol className="grid grid-cols-6 gap-2">
        {STAGES.map((s, i) => {
          const state = i < current || stage === 'done' ? 'done' : i === current ? 'active' : 'todo'
          return (
            <li key={s} className="flex flex-col items-center text-center">
              <span
                className={
                  'flex h-9 w-9 items-center justify-center rounded-full text-sm font-semibold ' +
                  (state === 'done'
                    ? 'bg-emerald-500 text-white'
                    : state === 'active'
                      ? (failed ? 'bg-rose-500 text-white' : 'animate-pulse bg-indigo-600 text-white')
                      : 'bg-slate-200 text-slate-500')
                }
              >
                {state === 'done' ? '✓' : i + 1}
              </span>
              <span className="mt-2 text-sm font-medium text-slate-800">{LABELS[s]}</span>
              <span className="text-xs text-slate-500">{HINTS[s]}</span>
            </li>
          )
        })}
      </ol>
      {text && stage !== 'done' && <p className="mt-4 text-center text-sm text-slate-600">{text}</p>}
    </div>
  )
}
