import React from 'react';
import { FlaskConical, Play, Terminal, ShieldAlert, CheckCircle2 } from 'lucide-react';
import { TestResultBadge, StatusBadge } from './Badges';

export function SecurityValidationView({
  model,
  metrics,
  selectedThreatFilterId,
  onClearThreatFilter,
  onRunSingleTest,
  onRunAllTests,
  runningTestId,
}) {
  const testCases = selectedThreatFilterId
    ? model.testCases.filter((tc) => tc.threatId === selectedThreatFilterId)
    : model.testCases;

  return (
    <div className="space-y-5">
      <div className="rounded-xl border border-slate-800 bg-slate-900/75 p-5 flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2 font-mono text-xs uppercase tracking-wider text-cyan-400">
            <FlaskConical className="h-4 w-4" />
            Controlled Simulation &amp; Security Test Validation
          </div>
          <h2 className="mt-1 font-display text-lg font-bold text-white">
            Generated Security Test Cases ({model.testCases.length})
          </h2>
          <p className="mt-1 text-xs text-slate-400">
            Tests are synthesized from STRIDE threats and executed against {model.environment}. Mark a threat Mitigated in STRIDE view and re-run to confirm remediation.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          {selectedThreatFilterId && (
            <button
              type="button"
              onClick={onClearThreatFilter}
              className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs font-medium text-slate-300 hover:bg-slate-800 cursor-pointer"
            >
              Show All Tests
            </button>
          )}
          <button
            type="button"
            onClick={onRunAllTests}
            disabled={Boolean(runningTestId)}
            className="inline-flex items-center gap-1.5 rounded-lg bg-cyan-500 px-3.5 py-2 text-xs font-semibold text-slate-950 hover:bg-cyan-400 disabled:opacity-60 cursor-pointer"
          >
            <Play className="h-3.5 w-3.5" />
            Run Full Validation Suite
          </button>
        </div>
      </div>

      {/* Validation Status Summary */}
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 flex items-center justify-between">
          <div>
            <div className="font-mono text-[11px] uppercase text-slate-400">Validated Passed</div>
            <div className="mt-1 font-display text-2xl font-bold text-emerald-300">
              {metrics.passedTests}
            </div>
          </div>
          <CheckCircle2 className="h-6 w-6 text-emerald-400/80" />
        </div>
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 flex items-center justify-between">
          <div>
            <div className="font-mono text-[11px] uppercase text-slate-400">Exploit Reproduced</div>
            <div className="mt-1 font-display text-2xl font-bold text-rose-300">
              {metrics.vulnerableTests}
            </div>
          </div>
          <ShieldAlert className="h-6 w-6 text-rose-400/80" />
        </div>
        <div className="rounded-xl border border-slate-800 bg-slate-900/70 p-4 flex items-center justify-between">
          <div>
            <div className="font-mono text-[11px] uppercase text-slate-400">Target Harness</div>
            <div className="mt-1 font-mono text-sm font-semibold text-cyan-300">
              {model.environment}
            </div>
          </div>
          <Terminal className="h-6 w-6 text-cyan-400/80" />
        </div>
      </div>

      {/* Test Cases List */}
      <div className="space-y-4">
        {testCases.map((tc) => {
          const linkedThreat = model.threats.find((t) => t.id === tc.threatId);
          const isRunning = runningTestId === tc.id || runningTestId === 'ALL';

          return (
            <div
              key={tc.id}
              className="rounded-xl border border-slate-800 bg-slate-900/80 p-5 space-y-3"
            >
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-mono text-xs font-semibold text-cyan-400">{tc.id}</span>
                    <span className="font-mono text-xs text-slate-400">→ {tc.threatId}</span>
                    <TestResultBadge status={isRunning ? 'Running...' : tc.lastRunStatus} />
                    {linkedThreat && <StatusBadge status={linkedThreat.status} />}
                  </div>
                  <h3 className="mt-2 font-display text-base font-semibold text-white">
                    {tc.title}
                  </h3>
                </div>

                <button
                  type="button"
                  onClick={() => onRunSingleTest(tc.id)}
                  disabled={Boolean(runningTestId)}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-cyan-500/40 bg-cyan-500/15 px-3 py-1.5 text-xs font-semibold text-cyan-200 hover:bg-cyan-500/25 disabled:opacity-50 cursor-pointer"
                >
                  <Play className="h-3.5 w-3.5" />
                  {isRunning ? 'Simulating...' : 'Run Test'}
                </button>
              </div>

              <div className="grid grid-cols-1 gap-2 sm:grid-cols-3 rounded-lg border border-slate-800 bg-slate-950/70 p-3 text-xs">
                <div>
                  <span className="font-mono text-[10px] uppercase text-slate-500">Environment</span>
                  <div className="mt-0.5 text-slate-200">{tc.environment}</div>
                </div>
                <div>
                  <span className="font-mono text-[10px] uppercase text-slate-500">Target Function</span>
                  <div className="mt-0.5 font-mono text-emerald-300">{tc.targetFunction}</div>
                </div>
                <div>
                  <span className="font-mono text-[10px] uppercase text-slate-500">Last Duration</span>
                  <div className="mt-0.5 font-mono text-slate-300">{tc.lastRunDuration}</div>
                </div>
              </div>

              <div className="text-xs text-slate-300 space-y-1">
                <div>
                  <span className="font-semibold text-slate-200">Test Procedure:</span> {tc.method}
                </div>
                <div>
                  <span className="font-semibold text-slate-200">Pass Criteria:</span> {tc.expected}
                </div>
              </div>

              <pre className="rounded-lg border border-slate-800 bg-slate-950 p-3.5 font-mono text-[11px] leading-relaxed text-slate-300 overflow-x-auto">
                {tc.simulationLog}
              </pre>
            </div>
          );
        })}
      </div>
    </div>
  );
}
