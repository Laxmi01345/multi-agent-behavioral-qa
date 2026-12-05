// Turns the list of events from the server into what the screen shows.
// The server sends small events in order (start, page, plan, step, judged, done, end);
// replaying them from the start always gives the same picture, so a refresh can't lose anything.

export const STAGES = ['mapper', 'planner', 'workers', 'judge', 'reproducer', 'done']

export function deriveRun(events) {
  const run = {
    site: null, limits: null, stage: null, stageText: '',
    pages: [], testCases: [], workers: {}, issues: [], replays: {}, summary: null, error: null, finished: false,
  }
  for (const e of events) {
    switch (e.type) {
      case 'start':
        run.site = e.site
        run.limits = e.limits
        break
      case 'stage':
        run.stage = e.stage
        run.stageText = e.text
        break
      case 'page':
        run.pages.push(e)
        break
      case 'plan':
        run.testCases = e.test_cases
        for (const tc of e.test_cases) {
          run.workers[tc.id] = { steps: [], verdict: 'waiting', summary: '', bugs: [], rejected: [], suspicions: 0 }
        }
        break
      case 'step': {
        const w = run.workers[e.id]
        if (w) {
          w.steps.push(e)
          w.verdict = 'running'
        } else if (e.id.startsWith('R-')) {
          run.replays[e.id.slice(2)] = { ...(run.replays[e.id.slice(2)] ?? {}), steps: e.step }
        }
        break
      }
      case 'issues':
        run.issues = e.issues
        run.stageText = e.text
        break
      case 'reproduced':
        run.replays[e.id] = { ...(run.replays[e.id] ?? {}), done: true, reproduced: e.reproduced }
        break
      case 'judged':
        Object.assign(run.workers[e.id] ?? {}, {
          verdict: e.verdict, summary: e.summary, bugs: e.bugs, rejected: e.rejected, suspicions: e.suspicions,
        })
        break
      case 'done':
        run.stage = 'done'
        run.summary = e
        break
      case 'error':
        run.error = e.text
        break
      case 'end':
        run.finished = true
        break
    }
  }
  return run
}
