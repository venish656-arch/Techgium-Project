import React, { useState } from 'react';
import {
  Shield,
  AlertTriangle,
  GitMerge,
  FlaskConical,
  Cpu,
  ZoomIn,
  ZoomOut,
  RotateCcw,
  FileCode2,
} from 'lucide-react';
import { SeverityBadge, StatusBadge, ZoneBadge, MatchStatusBadge } from './Badges';
import { AnimatedNumber } from './AnimatedNumber';

function RiskGauge({ score }) {
  const clamped = Math.max(0, Math.min(25, Number(score) || 0));
  const radius = 22;
  const circumference = 2 * Math.PI * radius;
  const strokeDashoffset = circumference - (clamped / 25) * circumference;
  const strokeColor =
    clamped >= 17 ? '#ef4444' : clamped >= 10 ? '#f59e0b' : clamped >= 5 ? '#eab308' : '#0d9488';

  return (
    <svg width="58" height="58" viewBox="0 0 58 58" className="shrink-0" aria-hidden="true">
      <circle cx="29" cy="29" r={radius} fill="none" stroke="#e2e8f0" strokeWidth="5" />
      <circle
        cx="29"
        cy="29"
        r={radius}
        fill="none"
        stroke={strokeColor}
        strokeWidth="5"
        strokeLinecap="round"
        strokeDasharray={circumference}
        strokeDashoffset={strokeDashoffset}
        transform="rotate(-90 29 29)"
      />
      <text
        x="29"
        y="33"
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
  project,
  metrics,
  selectedComponentId,
  onSelectComponent,
  onSelectThreat,
  onNavigateTab,
  searchQuery = '',
}) {
  const [zoom, setZoom] = useState(1);

  const components = project?.architecture?.components || [];
  const interfaces = project?.architecture?.interfaces || [];
  const functions = project?.plan?.functions || [];
  const mappings = project?.plan?.mappings || [];
  const threats = project?.plan?.threats || [];

  const q = searchQuery.trim().toLowerCase();
  const visibleComponents = q
    ? components.filter((c) => `${c.name} ${c.type} ${c.zone}`.toLowerCase().includes(q))
    : components;

  const selectedComponent =
    components.find((c) => c.id === selectedComponentId) || components[0] || null;

  // Dynamic grid layout for ALL components (no slice(0, 6) cap)
  const cols = Math.max(2, Math.min(3, Math.ceil(Math.sqrt(Math.max(1, components.length)))));
  const nodeW = 200;
  const nodeH = 74;
  const gapX = 96;
  const gapY = 82;
  const padX = 28;
  const padY = 28;

  const rows = Math.max(1, Math.ceil(components.length / cols));
  const svgWidth = padX * 2 + cols * nodeW + (cols - 1) * gapX;
  const svgHeight = padY * 2 + rows * nodeH + (rows - 1) * gapY;

  const nodeCoords = {};
  components.forEach((comp, idx) => {
    const col = idx % cols;
    const row = Math.floor(idx / cols);
    nodeCoords[comp.id] = {
      x: padX + col * (nodeW + gapX),
      y: padY + row * (nodeH + gapY),
    };
  });

  const componentInterfaces = selectedComponent
    ? interfaces.filter(
        (i) => i.source_id === selectedComponent.id || i.target_id === selectedComponent.id
      )
    : [];

  const linkedThreats = selectedComponent
    ? threats.filter((t) => t.component_id === selectedComponent.id)
    : [];

  return (
    <div className="space-y-6">
      {/* KPI Strip: Dynamic Statistics */}
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <div className="editorial-card rounded-xl p-5 flex items-center justify-between gap-3">
          <div>
            <div className="flex items-center gap-1.5 text-xs text-slate-500">
              <Shield className="h-3.5 w-3.5 text-blue-600" />
              <span className="font-mono font-semibold uppercase tracking-wider">Max Risk Score</span>
            </div>
            <div className="mt-2 flex items-baseline gap-2">
              <span className="font-display text-3xl font-bold text-slate-900">
                <AnimatedNumber value={metrics.maxRiskScore} />
              </span>
              <span className="font-mono text-xs text-slate-400">/ 25</span>
            </div>
            <div className="mt-1 font-mono text-xs font-semibold text-blue-700">
              {metrics.totalThreats === 0 ? 'Not Analyzed' : `${metrics.riskGrade} · Avg ${metrics.avgRiskScore}`}
            </div>
          </div>
          <RiskGauge score={metrics.maxRiskScore} />
        </div>

        <div className="editorial-card rounded-xl p-5">
          <div className="flex items-center justify-between text-xs text-slate-500">
            <span className="font-mono font-semibold uppercase tracking-wider">Interface Matching</span>
            <GitMerge className="h-4 w-4 text-teal-600" />
          </div>
          <div className="mt-2 flex items-baseline gap-2">
            <span className="font-display text-3xl font-bold text-slate-900">
              <AnimatedNumber value={metrics.matchedInterfaces} />/{metrics.totalInterfaces}
            </span>
            <span className="font-mono text-xs text-slate-500">
              ({metrics.parsedFunctions} fns)
            </span>
          </div>
          <div className="mt-2 flex flex-wrap gap-2 font-mono text-[11px]">
            <span className="text-teal-700 font-semibold">{metrics.matchedInterfaces} matched</span>
            <span className="text-amber-700 font-semibold">{metrics.reviewInterfaces} review</span>
            <span className="text-rose-700 font-semibold">{metrics.unmatchedInterfaces} unmatched</span>
          </div>
        </div>

        <div className="editorial-card rounded-xl p-5">
          <div className="flex items-center justify-between text-xs text-slate-500">
            <span className="font-mono font-semibold uppercase tracking-wider">STRIDE Reviews</span>
            <AlertTriangle className="h-4 w-4 text-rose-600" />
          </div>
          <div className="mt-2 flex items-baseline gap-3">
            <span className="font-display text-3xl font-bold text-slate-900">
              <AnimatedNumber value={metrics.totalThreats} />
            </span>
            <span className="font-mono text-xs font-semibold text-rose-700">
              {metrics.severityCounts.Critical} Crit · {metrics.severityCounts.High} High
            </span>
          </div>
          <div className="mt-2 font-mono text-[11px] text-slate-600">
            {metrics.severityCounts.Medium} Med · {metrics.severityCounts.Low} Low · {metrics.totalComponents} ECUs
          </div>
        </div>

        <div className="editorial-card rounded-xl p-5">
          <div className="flex items-center justify-between text-xs text-slate-500">
            <span className="font-mono font-semibold uppercase tracking-wider">Validation Verdicts</span>
            <FlaskConical className="h-4 w-4 text-blue-600" />
          </div>
          <div className="mt-2 flex items-baseline gap-2.5">
            <span className="font-display text-3xl font-bold text-slate-900">
              <AnimatedNumber value={metrics.passCount} />/{metrics.totalCases}
            </span>
            <span className="font-mono text-xs font-semibold text-teal-700">PASS</span>
          </div>
          <div className="mt-2 flex flex-wrap gap-2 font-mono text-[11px]">
            <span className="text-rose-700 font-semibold">{metrics.failCount} FAIL</span>
            <span className="text-amber-700 font-semibold">{metrics.errorCount} ERR</span>
            <span className="text-slate-600 font-semibold">{metrics.untestedCount} UNTESTED</span>
          </div>
        </div>
      </div>

      {/* Dynamic Architecture Graph + Inspector */}
      <div className="grid grid-cols-1 gap-6 xl:grid-cols-3">
        <div className="xl:col-span-2 editorial-card rounded-xl overflow-hidden">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 px-5 py-4 bg-slate-50/70">
            <div>
              <h2 className="font-display text-base font-bold text-slate-900">
                Architecture Topology ({components.length} Components · {interfaces.length} Interfaces)
              </h2>
              <p className="text-xs text-slate-600 mt-0.5">
                Connections reflect actual source_id → target_id interfaces. Zoom or scroll for larger architectures.
              </p>
            </div>
            <div className="flex items-center gap-1.5">
              <button
                type="button"
                onClick={() => setZoom((z) => Math.max(0.6, Number((z - 0.15).toFixed(2))))}
                className="rounded-lg border border-slate-200 bg-white p-1.5 text-slate-700 hover:bg-slate-50 cursor-pointer"
                title="Zoom Out"
                aria-label="Zoom Out"
              >
                <ZoomOut className="h-4 w-4" />
              </button>
              <span className="font-mono text-xs font-semibold text-slate-600 px-1.5">
                {Math.round(zoom * 100)}%
              </span>
              <button
                type="button"
                onClick={() => setZoom((z) => Math.min(1.8, Number((z + 0.15).toFixed(2))))}
                className="rounded-lg border border-slate-200 bg-white p-1.5 text-slate-700 hover:bg-slate-50 cursor-pointer"
                title="Zoom In"
                aria-label="Zoom In"
              >
                <ZoomIn className="h-4 w-4" />
              </button>
              <button
                type="button"
                onClick={() => setZoom(1)}
                className="rounded-lg border border-slate-200 bg-white p-1.5 text-slate-700 hover:bg-slate-50 cursor-pointer"
                title="Reset Zoom"
                aria-label="Reset Zoom"
              >
                <RotateCcw className="h-4 w-4" />
              </button>
            </div>
          </div>

          <div className="bg-cyber-grid-light p-5 space-y-5">
            {components.length === 0 ? (
              <div className="rounded-xl border border-slate-200 bg-white p-10 text-center text-sm text-slate-500">
                No components extracted yet. Upload architecture and source files to begin.
              </div>
            ) : (
              <div className="rounded-xl border border-slate-200 bg-white p-3 overflow-hidden">
                <svg
                  viewBox={`0 0 ${svgWidth} ${svgHeight}`}
                  style={zoom !== 1 ? { transform: `scale(${zoom})`, transformOrigin: 'center center' } : undefined}
                  className="w-full h-auto block rounded-lg bg-slate-50/70 border border-slate-100 transition-transform"
                  role="img"
                  aria-label="Dynamic Embedded Architecture Graph"
                >
                  <defs>
                    <pattern id="canvasGrid" width="24" height="24" patternUnits="userSpaceOnUse">
                      <path d="M 24 0 L 0 0 0 24" fill="none" stroke="#e2e8f0" strokeWidth="0.7" />
                    </pattern>
                    <marker
                      id="arrowEnd"
                      viewBox="0 0 10 10"
                      refX="8"
                      refY="5"
                      markerWidth="6"
                      markerHeight="6"
                      orient="auto"
                    >
                      <path d="M 0 1 L 10 5 L 0 9 z" fill="#2563eb" />
                    </marker>
                    <marker
                      id="arrowStart"
                      viewBox="0 0 10 10"
                      refX="2"
                      refY="5"
                      markerWidth="6"
                      markerHeight="6"
                      orient="auto"
                    >
                      <path d="M 10 1 L 0 5 L 10 9 z" fill="#0d9488" />
                    </marker>
                  </defs>
                  <rect width={svgWidth} height={svgHeight} fill="url(#canvasGrid)" />

                  {/* Draw Actual source_id -> target_id Interface Connections */}
                  {interfaces.map((iface) => {
                    const src = nodeCoords[iface.source_id];
                    const dst = nodeCoords[iface.target_id];
                    if (!src || !dst) return null;

                    const x1 = src.x + nodeW / 2;
                    const y1 = src.y + nodeH / 2;
                    const x2 = dst.x + nodeW / 2;
                    const y2 = dst.y + nodeH / 2;
                    const midX = (x1 + x2) / 2;
                    const midY = (y1 + y2) / 2;
                    const isBi = iface.direction === 'BIDIRECTIONAL';

                    return (
                      <g key={iface.id}>
                        <line
                          x1={x1}
                          y1={y1}
                          x2={x2}
                          y2={y2}
                          stroke={isBi ? '#0d9488' : '#2563eb'}
                          strokeWidth="2"
                          strokeDasharray={isBi ? '0' : '6 4'}
                          markerEnd="url(#arrowEnd)"
                          markerStart={isBi ? 'url(#arrowStart)' : undefined}
                        />
                        <rect
                          x={midX - 46}
                          y={midY - 10}
                          width="92"
                          height="18"
                          rx="4"
                          fill="#ffffff"
                          stroke="#cbd5e1"
                        />
                        <text
                          x={midX}
                          y={midY + 2}
                          textAnchor="middle"
                          fontSize="8.5"
                          fontWeight="600"
                          fill="#334155"
                          className="font-mono"
                        >
                          {iface.protocol.slice(0, 14)}
                        </text>
                      </g>
                    );
                  })}

                  {/* Render ALL Components Dynamically */}
                  {components.map((comp) => {
                    const pos = nodeCoords[comp.id];
                    if (!pos) return null;
                    const isSelected = selectedComponent?.id === comp.id;
                    const compThreats = threats.filter((t) => t.component_id === comp.id);
                    const hasCritical = compThreats.some((t) => t.severity === 'Critical');
                    const stroke = isSelected
                      ? '#2563eb'
                      : hasCritical
                        ? '#ef4444'
                        : compThreats.length > 0
                          ? '#f59e0b'
                          : '#0d9488';

                    return (
                      <g
                        key={comp.id}
                        transform={`translate(${pos.x}, ${pos.y})`}
                        onClick={() => onSelectComponent(comp.id)}
                        className="cursor-pointer"
                      >
                        <title>{`${comp.name} (${comp.type} · ${comp.zone})`}</title>
                        <rect
                          width={nodeW}
                          height={nodeH}
                          rx="10"
                          fill="#ffffff"
                          stroke={stroke}
                          strokeWidth={isSelected ? '2.5' : '1.5'}
                        />
                        <circle cx="14" cy="18" r="4" fill={stroke} />
                        <text x="24" y="21" fontSize="8.5" fontWeight="700" fill="#64748b" className="font-mono">
                          {comp.zone.toUpperCase()}
                        </text>
                        <foreignObject x="10" y="26" width={nodeW - 20} height="42">
                          <div className="font-display text-[11px] font-bold text-slate-900 leading-tight break-words">
                            {comp.name}
                          </div>
                          <div className="font-mono text-[9px] text-slate-500 truncate mt-0.5">
                            {comp.type}
                          </div>
                        </foreignObject>
                      </g>
                    );
                  })}
                </svg>
              </div>
            )}

            {/* Component Cards Grid (Full Names Accessible) */}
            <div className="grid grid-cols-1 gap-3.5 sm:grid-cols-2">
              {visibleComponents.map((comp, index) => {
                const isSelected = selectedComponent?.id === comp.id;
                const compThreats = threats.filter((t) => t.component_id === comp.id);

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
                        NODE {index + 1} · {comp.type}
                      </span>
                      <ZoneBadge zone={comp.zone} />
                    </div>
                    <div className="mt-2 font-display text-sm font-bold text-slate-900 break-words">
                      {comp.name}
                    </div>
                    <p className="mt-1.5 text-xs leading-relaxed text-slate-600">
                      {comp.summary || 'Extracted embedded component'}
                    </p>
                    <div className="mt-3 pt-2.5 border-t border-slate-100 flex items-center justify-between gap-2 font-mono text-[11px]">
                      <span className="text-slate-600">
                        {interfaces.filter((i) => i.source_id === comp.id || i.target_id === comp.id).length} interfaces
                      </span>
                      <span className={compThreats.length > 0 ? 'font-semibold text-rose-700' : 'font-semibold text-teal-700'}>
                        {compThreats.length} threat{compThreats.length === 1 ? '' : 's'}
                      </span>
                    </div>
                  </button>
                );
              })}
            </div>
          </div>
        </div>

        {/* Component Traceability Inspector */}
        <div className="space-y-5">
          {selectedComponent && (
            <div className="editorial-card rounded-xl p-5 space-y-4">
              <div className="flex items-center justify-between gap-2">
                <span className="font-mono text-[11px] font-semibold uppercase tracking-wider text-blue-700">
                  Component Inspector
                </span>
                <ZoneBadge zone={selectedComponent.zone} />
              </div>

              <div>
                <h3 className="font-display text-lg font-bold text-slate-900 break-words">
                  {selectedComponent.name}
                </h3>
                <p className="mt-1 text-xs leading-relaxed text-slate-600">
                  {selectedComponent.summary}
                </p>
              </div>

              <div>
                <div className="mb-2 font-mono text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                  Connected Interfaces ({componentInterfaces.length})
                </div>
                <div className="space-y-2">
                  {componentInterfaces.map((iface) => {
                    const map = mappings.find((m) => m.interface_id === iface.id);
                    const fn = map?.function_id
                      ? functions.find((f) => f.id === map.function_id)
                      : null;

                    return (
                      <div key={iface.id} className="rounded-lg border border-slate-200 bg-slate-50 p-3 space-y-1.5">
                        <div className="flex items-center justify-between gap-2">
                          <span className="font-mono text-xs font-bold text-slate-900">{iface.name}</span>
                          {map && <MatchStatusBadge status={map.status} />}
                        </div>
                        <div className="font-mono text-[11px] text-slate-600">
                          {iface.protocol} · {iface.direction}
                        </div>
                        {fn && (
                          <div className="inline-flex items-center gap-1 font-mono text-[11px] text-teal-700 font-semibold">
                            <FileCode2 className="h-3 w-3" />
                            {fn.name} ({fn.filename}:{fn.line_number})
                          </div>
                        )}
                      </div>
                    );
                  })}
                </div>
              </div>

              <div>
                <div className="mb-2 font-mono text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                  Linked Threats ({linkedThreats.length})
                </div>
                {linkedThreats.length === 0 ? (
                  <p className="text-xs text-slate-500">No threats linked to this component.</p>
                ) : (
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
                          <span className="font-mono text-[11px] font-bold text-slate-700">
                            Risk {threat.risk_score}/25
                          </span>
                        </div>
                        <div className="mt-1.5 text-xs font-bold text-slate-900">{threat.title}</div>
                      </button>
                    ))}
                  </div>
                )}
              </div>
            </div>
          )}

          <div className="editorial-card rounded-xl p-5">
            <div className="flex items-center justify-between">
              <h3 className="font-display text-sm font-bold text-slate-900">
                STRIDE Coverage
              </h3>
              <button
                type="button"
                onClick={() => onNavigateTab('stride')}
                className="font-mono text-[11px] font-semibold text-blue-600 hover:underline cursor-pointer"
              >
                Open STRIDE →
              </button>
            </div>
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
                      className={`h-full rounded-full ${cat.active > 0 ? 'bg-blue-600' : 'bg-teal-600'}`}
                      style={{
                        width:
                          cat.total === 0
                            ? '0%'
                            : `${Math.max(14, (cat.total / Math.max(1, metrics.totalThreats)) * 100)}%`,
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
