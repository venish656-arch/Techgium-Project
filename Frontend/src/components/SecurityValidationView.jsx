import React from 'react';
import { FlaskConical, Play, Terminal, ShieldAlert, CheckCircle2 } from 'lucide-react';
import { TestResultBadge, StatusBadge } from './Badges';
import { AnimatedNumber } from './AnimatedNumber';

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
      <div className="editorial-card rounded-xl overflow-hidden grid grid-cols-1 lg:grid-cols-12">
        <div className="lg:col-span-8 p-6 flex flex-wrap items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-2 font-mono text-xs font-semibold uppercase tracking-wider text-blue-700">
              <FlaskConical className="h-4 w-4" />
              Controlled Simulation &amp; Security Test Validation
            </div>
            <h2 className="mt-1.5 font-display text-xl font-bold text-slate-900">
              Generated Security Test Cases (<AnimatedNumber value={model.testCases.length} />)
            </h2>
            <p className="mt-1 text-xs sm:text-sm text-slate-600">
              Tests are synthesized from STRIDE threats and executed against {model.environment}. Mark a threat Mitigated in STRIDE view and re-run to confirm remediation.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2.5">
            {selectedThreatFilterId && (
              <button
                type="button"
                onClick={onClearThreatFilter}
                className="rounded-lg border border-slate-200 bg-white px-3.5 py-2 font-mono text-xs font-semibold text-slate-700 hover:bg-slate-50 cursor-pointer"
              >
                Show All Tests
              </button>
            )}
            <button
              type="button"
              onClick={onRunAllTests}
              disabled={Boolean(runningTestId)}
              className="inline-flex items-center gap-1.5 rounded-lg bg-blue-600 px-4 py-2.5 font-mono text-xs font-semibold text-white shadow-sm hover:bg-blue-700 disabled:opacity-60 cursor-pointer transition-colors"
            >
              <Play className="h-3.5 w-3.5" />
              Run Full Validation Suite
            </button>
          </div>
        </div>

        <div className="lg:col-span-4 border-t lg:border-t-0 lg:border-l border-slate-200 bg-slate-50">
          <img
            src="/images/hil-testbed.jpg"
            alt="HIL Automotive Security Testbed"
            className="h-40 lg:h-full w-full object-cover"
          />
        </div>
      </div>

      {/* Validation Status Summary */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
        <div className="editorial-card rounded-xl p-5 flex items-center justify-between">
          <div>
            <div className="font-mono text-[11px] font-semibold uppercase text-slate-500">Validated Passed</div>
            <div className="mt-1 font-display text-2xl font-bold text-teal-700">
              <AnimatedNumber value={metrics.passedTests} />
            </div>
          </div>
          <CheckCircle2 className="h-6 w-6 text-teal-600" />
        </div>
        <div className="editorial-card rounded-xl p-5 flex items-center justify-between">
          <div>
            <div className="font-mono text-[11px] font-semibold uppercase text-slate-500">Exploit Reproduced</div>
            <div className="mt-1 font-display text-2xl font-bold text-rose-700">
              <AnimatedNumber value={metrics.vulnerableTests} />
            </div>
          </div>
          <ShieldAlert className="h-6 w-6 text-rose-600" />
        </div>
        <div className="editorial-card rounded-xl p-5 flex items-center justify-between">
          <div>
            <div className="font-mono text-[11px] font-semibold uppercase text-slate-500">Target Harness</div>
            <div className="mt-1 font-mono text-sm font-bold text-blue-700">
              {model.environment}
            </div>
          </div>
          <Terminal className="h-6 w-6 text-blue-600" />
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
              className="editorial-card rounded-xl p-5 space-y-3.5"
            >
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-mono text-xs font-bold text-blue-700">{tc.id}</span>
                    <span className="font-mono text-xs text-slate-500">→ {tc.threatId}</span>
                    <TestResultBadge status={isRunning ? 'Running...' : tc.lastRunStatus} />
                    {linkedThreat && <StatusBadge status={linkedThreat.status} />}
                  </div>
                  <h3 className="mt-2 font-display text-base font-bold text-slate-900">
                    {tc.title}
                  </h3>
                </div>

                <button
                  type="button"
                  onClick={() => onRunSingleTest(tc.id)}
                  disabled={Boolean(runningTestId)}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-blue-200 bg-blue-50 px-3.5 py-2 font-mono text-xs font-semibold text-blue-700 hover:bg-blue-100 disabled:opacity-50 cursor-pointer transition-colors"
                >
                  <Play className="h-3.5 w-3.5" />
                  {isRunning ? 'Simulating...' : 'Run Test'}
                </button>
              </div>

              <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-3 rounded-lg border border-slate-200 bg-slate-50 p-3.5 text-xs">
                <div>
                  <span className="font-mono text-[10px] font-semibold uppercase text-slate-500">Environment</span>
                  <div className="mt-0.5 font-medium text-slate-900">{tc.environment}</div>
                </div>
                <div>
                  <span className="font-mono text-[10px] font-semibold uppercase text-slate-500">Target Function</span>
                  <div className="mt-0.5 font-mono font-semibold text-teal-700">{tc.targetFunction}</div>
                </div>
                <div>
                  <span className="font-mono text-[10px] font-semibold uppercase text-slate-500">Last Duration</span>
                  <div className="mt-0.5 font-mono text-slate-700">{tc.lastRunDuration}</div>
                </div>
              </div>

              <div className="text-xs text-slate-600 space-y-1 leading-relaxed">
                <div>
                  <span className="font-bold text-slate-900">Test Procedure:</span> {tc.method}
                </div>
                <div>
                  <span className="font-bold text-slate-900">Pass Criteria:</span> {tc.expected}
                </div>
              </div>

              <pre className="rounded-lg border border-slate-200 bg-slate-900 p-4 font-mono text-[11px] leading-relaxed text-slate-100 overflow-x-auto">
                {tc.simulationLog}
              </pre>
            </div>
          );
        })}
      </div>
    </div>
  );
}
