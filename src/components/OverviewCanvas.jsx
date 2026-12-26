import React from 'react';
import {
  Shield,
  AlertTriangle,
  GitMerge,
  FlaskConical,
  Cpu,
  ArrowRight,
  Lock,
  FileCode2,
} from 'lucide-react';
import { SeverityBadge, StatusBadge, ZoneBadge } from './Badges';

const PIPELINE_STEPS = [
  { label: '1. CV & ARXML', detail: 'Diagram + AUTOSAR XML', tab: 'matching' },
  { label: '2. C/C++ Static AST', detail: 'Functions & CWEs', tab: 'matching' },
  { label: '3. Hungarian Match', detail: 'Component ↔ Function', tab: 'matching' },
  { label: '4. STRIDE & Trees', detail: 'Threats & Attack Paths', tab: 'stride' },
  { label: '5. Sim Validation', detail: 'Controlled Testbed', tab: 'validation' },
];

export function OverviewCanvas({
  model,
  metrics,
  selectedComponentId,
  onSelectComponent,
  onSelectThreat,
  onNavigateTab,
}) {
  const selectedComponent =
    model.components.find((c) => c.id === selectedComponentId) || model.components[0];

  const matchedPair = model.hungarianMatches.find(
    (m) => selectedComponent && m.componentId === selectedComponent.id
  );
  const matchedFunction = matchedPair
    ? model.firmwareFunctions.find((f) => f.id === matchedPair.functionId)
    : null;

  const linkedThreats = model.threats.filter(
    (t) => selectedComponent && t.componentId === selectedComponent.id
  );

  return (
    <div className="space-y-6">
      {/* Traceable Embedded Pipeline Strip */}
      <div className="rounded-xl border border-slate-800 bg-slate-900/75 p-4">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <span className="font-mono text-[11px] uppercase tracking-wider text-cyan-400">
            Automated Artifact-to-Validation Pipeline
          </span>
          <span className="font-mono text-[11px] text-slate-400">
            MCU Target: <strong className="text-slate-200">{model.targetMcu}</strong>
          </span>
        </div>
        <div className="grid grid-cols-1 gap-2 sm:grid-cols-2 lg:grid-cols-5">
          {PIPELINE_STEPS.map((step) => (
            <button
              key={step.label}
              type="button"
              onClick={() => onNavigateTab(step.tab)}
              className="flex flex-col rounded-lg border border-slate-800 bg-slate-950/80 px-3 py-2.5 text-left hover:border-cyan-500/40 transition-colors cursor-pointer"
            >
              <span className="font-mono text-xs font-semibold text-cyan-300">{step.label}</span>
              <span className="mt-0.5 text-[11px] text-slate-400">{step.detail}</span>
            </button>
          ))}
        </div>
      </div>

      {/* KPI Strip */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <div className="rounded-xl border border-slate-800 bg-slate-900/75 p-4">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span className="font-mono uppercase tracking-wider">ECU Risk Score</span>
            <Shield className="h-4 w-4 text-cyan-400" />
          </div>
          <div className="mt-2 flex items-baseline gap-2.5">
            <span className="font-display text-3xl font-bold text-white">{metrics.riskScore}</span>
            <span className="font-mono text-xs text-slate-400">/ 100</span>
          </div>
          <div className="mt-1.5 text-xs font-medium text-cyan-300">{metrics.riskGrade}</div>
        </div>

        <div className="rounded-xl border border-slate-800 bg-slate-900/75 p-4">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span className="font-mono uppercase tracking-wider">Hungarian Match Rate</span>
            <GitMerge className="h-4 w-4 text-cyan-400" />
          </div>
          <div className="mt-2 flex items-baseline gap-2">
            <span className="font-display text-3xl font-bold text-white">{metrics.matchRate}%</span>
            <span className="font-mono text-xs text-slate-400">
              ({model.hungarianMatches.length}/{model.components.length} ECUs)
            </span>
          </div>
          <div className="mt-1.5 text-xs text-slate-400">
            ARXML / CV ↔ C/C++ Firmware
          </div>
        </div>

        <div className="rounded-xl border border-slate-800 bg-slate-900/75 p-4">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span className="font-mono uppercase tracking-wider">STRIDE Threats</span>
            <AlertTriangle className="h-4 w-4 text-rose-400" />
          </div>
          <div className="mt-2 flex items-baseline gap-3">
            <span className="font-display text-3xl font-bold text-white">
              {metrics.open + metrics.inProgress}
            </span>
            <span className="font-mono text-xs text-rose-300">
              {metrics.severityCounts.Critical} Critical · {metrics.severityCounts.High} High
            </span>
          </div>
          <div className="mt-1.5 text-xs text-slate-400">
            {metrics.mitigated} mitigated · {metrics.open} open
          </div>
        </div>

        <div className="rounded-xl border border-slate-800 bg-slate-900/75 p-4">
          <div className="flex items-center justify-between text-xs text-slate-400">
            <span className="font-mono uppercase tracking-wider">Sim Test Validation</span>
            <FlaskConical className="h-4 w-4 text-emerald-400" />
          </div>
          <div className="mt-2 flex items-baseline gap-2.5">
            <span className="font-display text-3xl font-bold text-white">
              {metrics.passedTests}/{metrics.totalTests}
            </span>
            <span className="font-mono text-xs text-rose-300">
              {metrics.vulnerableTests} reproduced
            </span>
          </div>
          <div className="mt-1.5 text-xs text-slate-400">
            Environment: {model.environment}
          </div>
        </div>
      </div>

      {/* Interactive Embedded Graph + Inspector */}
      <div className="grid grid-cols-1 gap-6 xl:grid-cols-3">
        <div className="xl:col-span-2 rounded-xl border border-slate-800 bg-slate-900/60 overflow-hidden">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-800 px-5 py-3.5 bg-slate-900/90">
            <div>
              <h2 className="font-display text-base font-semibold text-white">
                Embedded System Graph &amp; Communication Buses
              </h2>
              <p className="text-xs text-slate-400">
                Extracted from architecture diagram &amp; AUTOSAR XML. Click a node to inspect its matched firmware function.
              </p>
            </div>
            <button
              type="button"
              onClick={() => onNavigateTab('matching')}
              className="rounded-lg border border-cyan-500/40 bg-cyan-500/10 px-3 py-1.5 text-xs font-semibold text-cyan-300 hover:bg-cyan-500/20 cursor-pointer"
            >
              View Hungarian Matrix
            </button>
          </div>

          <div className="bg-cyber-grid p-5">
            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2">
              {model.components.map((comp, index) => {
                const isSelected = selectedComponent?.id === comp.id;
                const match = model.hungarianMatches.find((m) => m.componentId === comp.id);
                const fn = match
                  ? model.firmwareFunctions.find((f) => f.id === match.functionId)
                  : null;
                const activeThreats = model.threats.filter(
                  (t) => t.componentId === comp.id && t.status !== 'Mitigated'
                );

                return (
                  <button
                    key={comp.id}
                    type="button"
                    onClick={() => onSelectComponent(comp.id)}
                    className={`flex flex-col rounded-xl border p-4 text-left transition-all cursor-pointer ${
                      isSelected
                        ? 'border-cyan-400 bg-slate-900/95 shadow-[0_0_0_1px_rgba(34,211,238,0.35)]'
                        : 'border-slate-800 bg-slate-950/85 hover:border-slate-700 hover:bg-slate-900/90'
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="inline-flex items-center gap-1.5 font-mono text-[11px] text-slate-400">
                        <Cpu className="h-3.5 w-3.5 text-cyan-400" />
                        ECU 0{index + 1} · {comp.source}
                      </span>
                      <ZoneBadge zone={comp.zone} />
                    </div>
                    <div className="mt-2 font-display text-sm font-semibold text-white">
                      {comp.name}
                    </div>
                    <div className="mt-1 font-mono text-[11px] text-cyan-300/90">
                      Bus: {comp.bus}
                    </div>
                    <p className="mt-1.5 text-xs leading-relaxed text-slate-400 line-clamp-2">
                      {comp.summary}
                    </p>
                    <div className="mt-3 pt-2.5 border-t border-slate-800/90 flex items-center justify-between gap-2 text-[11px]">
                      <span className="truncate font-mono text-slate-300">
                        {fn ? `↳ ${fn.name}` : 'Unmatched'}
                      </span>
                      <span
                        className={`shrink-0 font-mono font-medium ${
                          activeThreats.length > 0 ? 'text-rose-300' : 'text-emerald-300'
                        }`}
                      >
                        {activeThreats.length} open
                      </span>
                    </div>
                  </button>
                );
              })}
            </div>

            <div className="mt-5 rounded-xl border border-slate-800 bg-slate-950/90 p-3.5">
              <div className="mb-2 flex items-center gap-2 font-mono text-[11px] uppercase tracking-wider text-slate-400">
                <Lock className="h-3.5 w-3.5 text-cyan-400" />
                Hardware &amp; Bus Trust Boundaries
              </div>
              <div className="flex flex-wrap gap-2">
                {model.trustBoundaries.map((boundary) => (
                  <span
                    key={boundary}
                    className="inline-flex items-center gap-1.5 rounded-lg border border-slate-800 bg-slate-900 px-2.5 py-1 font-mono text-xs text-slate-300"
                  >
                    <ArrowRight className="h-3 w-3 text-cyan-400" />
                    {boundary}
                  </span>
                ))}
              </div>
            </div>
          </div>
        </div>

        {/* Selected Node + Hungarian Link Inspector */}
        <div className="space-y-5">
          {selectedComponent && (
            <div className="rounded-xl border border-slate-800 bg-slate-900/80 p-5 space-y-4">
              <div className="flex items-center justify-between gap-2">
                <span className="font-mono text-[11px] uppercase tracking-wider text-cyan-400">
                  Component Traceability
                </span>
                <ZoneBadge zone={selectedComponent.zone} />
              </div>

              <div>
                <h3 className="font-display text-lg font-bold text-white">
                  {selectedComponent.name}
                </h3>
                <p className="mt-1 text-xs leading-relaxed text-slate-300">
                  {selectedComponent.summary}
                </p>
              </div>

              {matchedFunction && matchedPair && (
                <div className="rounded-lg border border-cyan-500/30 bg-cyan-500/8 p-3.5 space-y-1.5">
                  <div className="flex items-center justify-between text-xs">
                    <span className="inline-flex items-center gap-1.5 font-mono font-semibold text-cyan-300">
                      <FileCode2 className="h-3.5 w-3.5" />
                      Hungarian Match
                    </span>
                    <span className="rounded bg-cyan-500/20 px-1.5 py-0.5 font-mono text-[11px] text-cyan-200">
                      {Math.round(matchedPair.confidence * 100)}% match
                    </span>
                  </div>
                  <div className="font-mono text-xs font-semibold text-white">
                    {matchedFunction.name}
                  </div>
                  <div className="font-mono text-[11px] text-slate-400">
                    {matchedFunction.file} · {matchedPair.signalLink}
                  </div>
                </div>
              )}

              <div>
                <div className="mb-2 font-mono text-[11px] uppercase tracking-wider text-slate-400">
                  Linked STRIDE Threats ({linkedThreats.length})
                </div>
                <div className="space-y-2">
                  {linkedThreats.map((threat) => (
                    <button
                      key={threat.id}
                      type="button"
                      onClick={() => onSelectThreat(threat.id)}
                      className="w-full rounded-lg border border-slate-800 bg-slate-950/75 p-2.5 text-left hover:border-cyan-500/40 cursor-pointer"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <SeverityBadge severity={threat.severity} />
                        <StatusBadge status={threat.status} />
                      </div>
                      <div className="mt-1.5 text-xs font-medium text-slate-100">
                        {threat.title}
                      </div>
                    </button>
                  ))}
                </div>
              </div>
            </div>
          )}

          <div className="rounded-xl border border-slate-800 bg-slate-900/75 p-5">
            <h3 className="font-display text-sm font-semibold text-white">
              STRIDE Coverage Breakdown
            </h3>
            <div className="mt-3.5 space-y-2.5">
              {metrics.strideCoverage.map((cat) => (
                <div key={cat.id} className="space-y-1">
                  <div className="flex items-center justify-between text-xs">
                    <span className="flex items-center gap-2 text-slate-300">
                      <span className="inline-flex h-5 w-5 items-center justify-center rounded bg-slate-800 font-mono text-[11px] font-semibold text-cyan-300">
                        {cat.short}
                      </span>
                      {cat.label}
                    </span>
                    <span className="font-mono text-slate-400">
                      {cat.active} open / {cat.total}
                    </span>
                  </div>
                  <div className="h-1.5 w-full overflow-hidden rounded-full bg-slate-800">
                    <div
                      className={`h-full rounded-full ${
                        cat.active > 0 ? 'bg-cyan-400' : 'bg-emerald-500/70'
                      }`}
                      style={{
                        width:
                          cat.total === 0
                            ? '0%'
                            : `${Math.max(14, (cat.total / Math.max(1, metrics.total)) * 100)}%`,
                      }}
                    />
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
