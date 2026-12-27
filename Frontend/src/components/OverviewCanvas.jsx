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
import { AnimatedNumber } from './AnimatedNumber';

function RiskGauge({ score }) {
  const clamped = Math.max(0, Math.min(100, Number(score) || 0));
  const radius = 22;
  const circumference = 2 * Math.PI * radius;
  const strokeDashoffset = circumference - (clamped / 100) * circumference;
  const strokeColor =
    clamped >= 70 ? '#ef4444' : clamped >= 40 ? '#f59e0b' : '#0d9488';

  return (
    <svg width="56" height="56" viewBox="0 0 56 56" className="shrink-0" aria-hidden="true">
      <circle
        cx="28"
        cy="28"
        r={radius}
        fill="none"
        stroke="#e2e8f0"
        strokeWidth="5"
      />
      <circle
        cx="28"
        cy="28"
        r={radius}
        fill="none"
        stroke={strokeColor}
        strokeWidth="5"
        strokeLinecap="round"
        strokeDasharray={circumference}
        strokeDashoffset={strokeDashoffset}
        transform="rotate(-90 28 28)"
      />
      <text
        x="28"
        y="32"
        textAnchor="middle"
        fontSize="12"
        fontWeight="700"
        fill="#0f172a"
        className="font-mono"
      >
        {clamped}
      </text>
    </svg>
  );
}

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

  // Layout coordinates for up to 6 ECU nodes in the interactive SVG topology
  const nodePositions = [
    { x: 30, y: 36 },
    { x: 245, y: 36 },
    { x: 460, y: 36 },
    { x: 135, y: 175 },
    { x: 360, y: 175 },
    { x: 245, y: 175 },
  ];

  const svgNodes = model.components.slice(0, 6).map((comp, idx) => {
    const pos = nodePositions[idx] || { x: 40 + idx * 140, y: 100 };
    const openCount = model.threats.filter(
      (t) => t.componentId === comp.id && t.status !== 'Mitigated'
    ).length;
    const hasCritical = model.threats.some(
      (t) => t.componentId === comp.id && t.status !== 'Mitigated' && t.severity === 'Critical'
    );
    return {
      comp,
      x: pos.x,
      y: pos.y,
      openCount,
      stroke: hasCritical ? '#ef4444' : openCount > 0 ? '#f59e0b' : '#0d9488',
      idx,
    };
  });

  return (
    <div className="space-y-6">
      {/* KPI Strip with Visual Gauges */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <div className="editorial-card rounded-xl p-5 flex items-center justify-between gap-3">
          <div>
            <div className="flex items-center gap-1.5 text-xs text-slate-500">
              <Shield className="h-3.5 w-3.5 text-blue-600" />
              <span className="font-mono font-semibold uppercase tracking-wider">ECU Risk Score</span>
            </div>
            <div className="mt-2 flex items-baseline gap-2">
              <span className="font-display text-3xl font-bold text-slate-900">
                <AnimatedNumber value={metrics.riskScore} />
              </span>
              <span className="font-mono text-xs text-slate-400">/ 100</span>
            </div>
            <div className="mt-1 font-mono text-xs font-semibold text-blue-700">{metrics.riskGrade}</div>
          </div>
          <RiskGauge score={metrics.riskScore} />
        </div>

        <div className="editorial-card rounded-xl p-5">
          <div className="flex items-center justify-between text-xs text-slate-500">
            <span className="font-mono font-semibold uppercase tracking-wider">Hungarian Match Rate</span>
            <GitMerge className="h-4 w-4 text-teal-600" />
          </div>
          <div className="mt-2 flex items-baseline gap-2">
            <span className="font-display text-3xl font-bold text-slate-900">
              <AnimatedNumber value={metrics.matchRate} suffix="%" />
            </span>
            <span className="font-mono text-xs text-slate-500">
              ({model.hungarianMatches.length}/{model.components.length} ECUs)
            </span>
          </div>
          <div className="mt-2.5 h-2 w-full rounded-full bg-slate-100 overflow-hidden">
            <div
              className="h-full rounded-full bg-teal-600 transition-all"
              style={{ width: `${metrics.matchRate}%` }}
            />
          </div>
        </div>

        <div className="editorial-card rounded-xl p-5">
          <div className="flex items-center justify-between text-xs text-slate-500">
            <span className="font-mono font-semibold uppercase tracking-wider">STRIDE Threats</span>
            <AlertTriangle className="h-4 w-4 text-rose-600" />
          </div>
          <div className="mt-2 flex items-baseline gap-3">
            <span className="font-display text-3xl font-bold text-slate-900">
              <AnimatedNumber value={metrics.open + metrics.inProgress} />
            </span>
            <span className="font-mono text-xs font-semibold text-rose-700">
              {metrics.severityCounts.Critical} Critical · {metrics.severityCounts.High} High
            </span>
          </div>
          <div className="mt-1.5 text-xs text-slate-600">
            {metrics.mitigated} mitigated · {metrics.open} open
          </div>
        </div>

        <div className="editorial-card rounded-xl p-5">
          <div className="flex items-center justify-between text-xs text-slate-500">
            <span className="font-mono font-semibold uppercase tracking-wider">Sim Test Validation</span>
            <FlaskConical className="h-4 w-4 text-teal-600" />
          </div>
          <div className="mt-2 flex items-baseline gap-2.5">
            <span className="font-display text-3xl font-bold text-slate-900">
              <AnimatedNumber value={metrics.passedTests} />/{metrics.totalTests}
            </span>
            <span className="font-mono text-xs font-semibold text-rose-700">
              {metrics.vulnerableTests} reproduced
            </span>
          </div>
          <div className="mt-1.5 text-xs text-slate-600">
            Environment: {model.environment}
          </div>
        </div>
      </div>

      {/* Interactive Embedded Graph + Inspector */}
      <div className="grid grid-cols-1 gap-6 xl:grid-cols-3">
        <div className="xl:col-span-2 editorial-card rounded-xl overflow-hidden">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 px-5 py-4 bg-slate-50/70">
            <div>
              <h2 className="font-display text-base font-bold text-slate-900">
                Embedded System Graph &amp; Communication Buses
              </h2>
              <p className="text-xs text-slate-600 mt-0.5">
                Interactive hardware-to-firmware topology. Click any ECU node in the graph or cards below to inspect its matched C/C++ function.
              </p>
            </div>
            <button
              type="button"
              onClick={() => onNavigateTab('matching')}
              className="rounded-lg border border-blue-200 bg-blue-50 px-3.5 py-2 font-mono text-xs font-semibold text-blue-700 hover:bg-blue-100 cursor-pointer transition-colors"
            >
              View Hungarian Matrix
            </button>
          </div>

          <div className="bg-cyber-grid-light p-5 space-y-5">
            {/* Interactive Live SVG Bus Topology */}
            <div className="rounded-xl border border-slate-200 bg-white p-3 shadow-2xs overflow-hidden">
              <div className="flex items-center justify-between px-2 pb-2 text-[11px] font-mono text-slate-500">
                <span className="font-semibold text-blue-700">LIVE HARDWARE / BUS TOPOLOGY</span>
                <span>Click node to inspect</span>
              </div>
              <svg
                viewBox="0 0 660 270"
                className="w-full h-auto block rounded-lg bg-slate-50/70 border border-slate-100"
                role="img"
                aria-label="Interactive Embedded ECU Bus Graph"
              >
                <defs>
                  <pattern id="canvasGrid" width="24" height="24" patternUnits="userSpaceOnUse">
                    <path d="M 24 0 L 0 0 0 24" fill="none" stroke="#e2e8f0" strokeWidth="0.7" />
                  </pattern>
                </defs>
                <rect width="660" height="270" fill="url(#canvasGrid)" />

                {/* Animated Bus Connections between sequential ECUs */}
                {svgNodes.map((node, i) => {
                  if (i === svgNodes.length - 1) return null;
                  const next = svgNodes[i + 1];
                  const x1 = node.x + 85;
                  const y1 = node.y + 34;
                  const x2 = next.x + 85;
                  const y2 = next.y + 34;
                  return (
                    <g key={`edge-${node.comp.id}-${next.comp.id}`}>
                      <path
                        d={`M ${x1} ${y1} L ${x2} ${y2}`}
                        fill="none"
                        stroke="#cbd5e1"
                        strokeWidth="3"
                      />
                      <path
                        d={`M ${x1} ${y1} L ${x2} ${y2}`}
                        fill="none"
                        stroke={node.openCount > 0 ? '#ef4444' : '#2563eb'}
                        strokeWidth="2"
                        className="animate-pulse-flow"
                      />
                    </g>
                  );
                })}

                {/* Interactive ECU Nodes */}
                {svgNodes.map(({ comp, x, y, openCount, stroke, idx }) => {
                  const isSelected = selectedComponent?.id === comp.id;
                  return (
                    <g
                      key={comp.id}
                      transform={`translate(${x}, ${y})`}
                      onClick={() => onSelectComponent(comp.id)}
                      className="cursor-pointer"
                    >
                      <rect
                        width="170"
                        height="68"
                        rx="9"
                        fill="#ffffff"
                        stroke={isSelected ? '#2563eb' : stroke}
                        strokeWidth={isSelected ? '2.5' : '1.5'}
                      />
                      <circle cx="14" cy="18" r="4.5" fill={stroke} />
                      <text
                        x="25"
                        y="21"
                        fontSize="9"
                        fontWeight="700"
                        fill="#64748b"
                        className="font-mono"
                      >
                        ECU 0{idx + 1} · {comp.zone.toUpperCase()}
                      </text>
                      <text
                        x="12"
                        y="40"
                        fontSize="11"
                        fontWeight="700"
                        fill="#0f172a"
                        className="font-display"
                      >
                        {comp.name.length > 21 ? `${comp.name.slice(0, 20)}…` : comp.name}
                      </text>
                      <text
                        x="12"
                        y="56"
                        fontSize="9"
                        fill={openCount > 0 ? '#be123c' : '#0f766e'}
                        fontWeight="600"
                        className="font-mono"
                      >
                        {comp.bus.split(' ')[0]} · {openCount} open threat{openCount === 1 ? '' : 's'}
                      </text>
                    </g>
                  );
                })}
              </svg>
            </div>

            {/* ECU Node Cards */}
            <div className="grid grid-cols-1 gap-3.5 sm:grid-cols-2">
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
                        ? 'border-blue-600 bg-white ring-2 ring-blue-600/15 shadow-md'
                        : 'border-slate-200 bg-white/95 hover:border-blue-300 hover:shadow-sm'
                    }`}
                  >
                    <div className="flex items-center justify-between gap-2">
                      <span className="inline-flex items-center gap-1.5 font-mono text-[11px] font-semibold text-slate-500">
                        <Cpu className="h-3.5 w-3.5 text-blue-600" />
                        ECU 0{index + 1} · {comp.source}
                      </span>
                      <ZoneBadge zone={comp.zone} />
                    </div>
                    <div className="mt-2 font-display text-sm font-bold text-slate-900">
                      {comp.name}
                    </div>
                    <div className="mt-1 font-mono text-[11px] font-medium text-blue-700">
                      Bus: {comp.bus}
                    </div>
                    <p className="mt-1.5 text-xs leading-relaxed text-slate-600 line-clamp-2">
                      {comp.summary}
                    </p>
                    <div className="mt-3 pt-2.5 border-t border-slate-100 flex items-center justify-between gap-2 text-[11px]">
                      <span className="truncate font-mono text-slate-700">
                        {fn ? `↳ ${fn.name}` : 'Unmatched'}
                      </span>
                      <span
                        className={`shrink-0 font-mono font-semibold ${
                          activeThreats.length > 0 ? 'text-rose-700' : 'text-teal-700'
                        }`}
                      >
                        {activeThreats.length} open
                      </span>
                    </div>
                  </button>
                );
              })}
            </div>
          </div>
        </div>

        {/* Selected Node + Hungarian Link Inspector */}
        <div className="space-y-5">
          <div className="editorial-card rounded-xl overflow-hidden">
            <div className="h-36 w-full overflow-hidden border-b border-slate-200 bg-white">
              <img
                src="/images/zonal-architecture.jpg"
                alt="Embedded ECU Zonal Architecture"
                className="h-full w-full object-cover"
              />
            </div>
            <div className="px-4 py-2.5 bg-slate-50/70 flex items-center justify-between text-[11px] font-mono">
              <span className="font-semibold text-slate-700">TARGET HARDWARE MODEL</span>
              <span className="text-blue-700 font-semibold">{model.targetMcu.split(' ')[0]}</span>
            </div>
          </div>

          {selectedComponent && (
            <div className="editorial-card rounded-xl p-5 space-y-4">
              <div className="flex items-center justify-between gap-2">
                <span className="font-mono text-[11px] font-semibold uppercase tracking-wider text-blue-700">
                  Component Traceability
                </span>
                <ZoneBadge zone={selectedComponent.zone} />
              </div>

              <div>
                <h3 className="font-display text-lg font-bold text-slate-900">
                  {selectedComponent.name}
                </h3>
                <p className="mt-1.5 text-xs leading-relaxed text-slate-600">
                  {selectedComponent.summary}
                </p>
              </div>

              {matchedFunction && matchedPair && (
                <div className="rounded-lg border border-blue-200 bg-blue-50/60 p-3.5 space-y-1.5">
                  <div className="flex items-center justify-between text-xs">
                    <span className="inline-flex items-center gap-1.5 font-mono font-bold text-blue-700">
                      <FileCode2 className="h-3.5 w-3.5" />
                      Hungarian Match
                    </span>
                    <span className="rounded bg-blue-600 px-2 py-0.5 font-mono text-[11px] font-semibold text-white">
                      {Math.round(matchedPair.confidence * 100)}% match
                    </span>
                  </div>
                  <div className="font-mono text-xs font-bold text-slate-900">
                    {matchedFunction.name}
                  </div>
                  <div className="font-mono text-[11px] text-slate-600">
                    {matchedFunction.file} · {matchedPair.signalLink}
                  </div>
                </div>
              )}

              <div>
                <div className="mb-2 font-mono text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                  Linked STRIDE Threats ({linkedThreats.length})
                </div>
                <div className="space-y-2">
                  {linkedThreats.map((threat) => (
                    <button
                      key={threat.id}
                      type="button"
                      onClick={() => onSelectThreat(threat.id)}
                      className="w-full rounded-lg border border-slate-200 bg-slate-50/70 p-3 text-left hover:border-blue-400 hover:bg-blue-50/40 cursor-pointer transition-colors"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <SeverityBadge severity={threat.severity} />
                        <StatusBadge status={threat.status} />
                      </div>
                      <div className="mt-2 text-xs font-bold text-slate-900">
                        {threat.title}
                      </div>
                    </button>
                  ))}
                </div>
              </div>
            </div>
          )}

          <div className="editorial-card rounded-xl p-5">
            <h3 className="font-display text-sm font-bold text-slate-900">
              STRIDE Coverage Breakdown
            </h3>
            <div className="mt-4 space-y-3">
              {metrics.strideCoverage.map((cat) => (
                <div key={cat.id} className="space-y-1.5">
                  <div className="flex items-center justify-between text-xs">
                    <span className="flex items-center gap-2 text-slate-700 font-medium">
                      <span className="inline-flex h-5 w-5 items-center justify-center rounded bg-blue-50 border border-blue-200 font-mono text-[11px] font-bold text-blue-700">
                        {cat.short}
                      </span>
                      {cat.label}
                    </span>
                    <span className="font-mono text-slate-500">
                      {cat.active} open / {cat.total}
                    </span>
                  </div>
                  <div className="h-2 w-full overflow-hidden rounded-full bg-slate-100">
                    <div
                      className={`h-full rounded-full ${
                        cat.active > 0 ? 'bg-blue-600' : 'bg-teal-600'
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
