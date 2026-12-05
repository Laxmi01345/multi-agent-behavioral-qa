import { useEffect, useRef, useState } from 'react'
import Report from './components/Report'
import RunForm from './components/RunForm'
import StageBar from './components/StageBar'
import WorkerCard from './components/WorkerCard'
import { deriveRun } from './runState'

export default function App() {
  const [presets, setPresets] = useState([])
  const [events, setEvents] = useState([])
  const [running, setRunning] = useState(false)
  const [formError, setFormError] = useState('')
  const source = useRef(null)

  useEffect(() => {
    fetch('/api/presets').then((r) => r.json()).then(setPresets).catch(() => {})
    return () => source.current?.close()
  }, [])

  async function start(url, rules) {
    setFormError('')
    const res = await fetch('/api/runs', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ url, rules }),
    }).catch(() => null)
    if (!res) return setFormError('Cannot reach the server. Is it running? (uvicorn server:app --port 8001)')
    const body = await res.json()
    if (!res.ok) return setFormError(typeof body.detail === 'string' ? body.detail : 'The form was refused.')

    setEvents([])
    setRunning(true)
    // Live progress: the server pushes one event per message (Server-Sent Events).
    const es = new EventSource(`/api/runs/${body.id}/events`)
    source.current = es
    es.onmessage = (msg) => {
      const event = JSON.parse(msg.data)
      setEvents((prev) => [...prev, event])
      if (event.type === 'end') {
        es.close()
        setRunning(false)
      }
    }
    es.onerror = () => {
      es.close()
      setRunning(false)
    }
  }

  const run = deriveRun(events)
  const maxSteps = run.limits?.max_steps ?? 15

  return (
    <div className="min-h-screen bg-slate-50">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto max-w-6xl px-6 py-4">
          <h1 className="text-xl font-bold text-slate-900">Behavioral QA</h1>
          <p className="text-sm text-slate-500">
            AI agents test a website like real users and report only the bugs they can prove.
          </p>
        </div>
      </header>

      <main className="mx-auto grid max-w-6xl gap-6 px-6 py-8 lg:grid-cols-[380px_1fr]">
        <aside className="space-y-4">
          <RunForm presets={presets} disabled={running} onStart={start} />
          {formError && <p className="rounded-lg bg-rose-50 p-3 text-sm text-rose-700">{formError}</p>}
        </aside>

        <section className="space-y-6">
          {events.length === 0 ? (
            <div className="rounded-2xl border border-dashed border-slate-300 p-10 text-center text-slate-500">
              Enter a website and its rules, then press <span className="font-medium">Start testing</span>.
              <br />
              You'll see the Mapper, Planner, Workers and Judge work here live.
            </div>
          ) : (
            <>
              <StageBar stage={run.stage} text={run.stageText} failed={!!run.error} />

              {run.error && (
                <p className="rounded-xl bg-rose-50 p-4 text-sm text-rose-700">The run stopped: {run.error}</p>
              )}

              {run.pages.length > 0 && (
                <div className="rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
                  <h2 className="font-semibold text-slate-900">Pages found by the Mapper ({run.pages.length})</h2>
                  <ul className="mt-3 flex flex-wrap gap-2">
                    {run.pages.map((p) => (
                      <li key={p.url} className="rounded-lg bg-slate-100 px-3 py-1 text-sm text-slate-700" title={p.url}>
                        {p.title || new URL(p.url).pathname}
                      </li>
                    ))}
                  </ul>
                </div>
              )}

              {run.testCases.length > 0 && (
                <div>
                  <h2 className="mb-3 font-semibold text-slate-900">
                    Test cases from the Planner ({run.testCases.length}), one Worker each
                  </h2>
                  <div className="grid gap-4 md:grid-cols-2">
                    {run.testCases.map((tc) => (
                      <WorkerCard key={tc.id} testCase={tc} worker={run.workers[tc.id]} maxSteps={maxSteps} />
                    ))}
                  </div>
                </div>
              )}

              {run.summary && <Report run={run} />}
            </>
          )}
        </section>
      </main>
    </div>
  )
}
