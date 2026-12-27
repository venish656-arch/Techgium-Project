import React, { useState } from 'react';
import { STRIDE_CATEGORIES } from '../data/embeddedModels';
import { SeverityBadge, StatusBadge, StrideBadge } from './Badges';
import { ShieldCheck, FileCode2, GitBranch, FlaskConical } from 'lucide-react';
import { AnimatedNumber } from './AnimatedNumber';

export function StrideAttackTreeView({
  threats,
  selectedThreatId,
  onSelectThreat,
  onUpdateThreatStatus,
  onJumpToValidation,
  searchQuery,
}) {
  const [strideFilter, setStrideFilter] = useState('All');
  const [severityFilter, setSeverityFilter] = useState('All');
  const [statusFilter, setStatusFilter] = useState('All');

  const filtered = threats.filter((t) => {
    if (strideFilter !== 'All' && t.stride !== strideFilter) return false;
    if (severityFilter !== 'All' && t.severity !== severityFilter) return false;
    if (statusFilter !== 'All' && t.status !== statusFilter) return false;
    if (searchQuery.trim()) {
      const q = searchQuery.toLowerCase();
      const hay = `${t.id} ${t.title} ${t.componentName} ${t.functionName} ${t.cwe} ${t.stride}`.toLowerCase();
      if (!hay.includes(q)) return false;
    }
    return true;
  });

  const activeThreat =
    filtered.find((t) => t.id === selectedThreatId) ||
    threats.find((t) => t.id === selectedThreatId) ||
    filtered[0] ||
    null;

  return (
    <div className="space-y-5">
      <div className="editorial-card rounded-xl overflow-hidden grid grid-cols-1 lg:grid-cols-12">
        <div className="lg:col-span-9 p-5 flex flex-col justify-center">
          <div className="font-mono text-xs font-semibold uppercase tracking-wider text-blue-700">
            STRIDE Threat Modeling &amp; Deterministic Attack Trees
          </div>
          <h2 className="mt-1 font-display text-lg font-bold text-slate-900">
            <AnimatedNumber value={threats.length} /> Identified Hardware-to-Firmware Attack Paths
          </h2>
          <p className="mt-1 text-xs text-slate-600">
            Filter by STRIDE category, severity, or mitigation status and inspect multi-branch AND/OR exploit paths.
          </p>
        </div>
        <div className="lg:col-span-3 border-t lg:border-t-0 lg:border-l border-slate-200 bg-white">
          <img
            src="/images/zonal-architecture.jpg"
            alt="Zonal Gateway Threat Surface"
            className="h-28 lg:h-full w-full object-cover"
          />
        </div>
      </div>

      <div className="editorial-card flex flex-wrap items-center gap-4 rounded-xl p-4">
        <div>
          <label className="block font-mono text-[10px] font-semibold uppercase text-slate-500 mb-1">
            STRIDE Category
          </label>
          <select
            value={strideFilter}
            onChange={(e) => setStrideFilter(e.target.value)}
            className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-1.5 font-mono text-xs text-slate-900 focus:border-blue-600 focus:bg-white focus:outline-none"
          >
            <option value="All">All STRIDE ({threats.length})</option>
            {STRIDE_CATEGORIES.map((c) => (
              <option key={c.id} value={c.id}>
                {c.label}
              </option>
            ))}
          </select>
        </div>

        <div>
          <label className="block font-mono text-[10px] font-semibold uppercase text-slate-500 mb-1">
            Severity
          </label>
          <select
            value={severityFilter}
            onChange={(e) => setSeverityFilter(e.target.value)}
            className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-1.5 font-mono text-xs text-slate-900 focus:border-blue-600 focus:bg-white focus:outline-none"
          >
            <option value="All">All Severities</option>
            <option value="Critical">Critical</option>
            <option value="High">High</option>
            <option value="Medium">Medium</option>
            <option value="Low">Low</option>
          </select>
        </div>

        <div>
          <label className="block font-mono text-[10px] font-semibold uppercase text-slate-500 mb-1">
            Status
          </label>
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-1.5 font-mono text-xs text-slate-900 focus:border-blue-600 focus:bg-white focus:outline-none"
          >
            <option value="All">All Statuses</option>
            <option value="Open">Open</option>
            <option value="In Progress">In Progress</option>
            <option value="Mitigated">Mitigated</option>
          </select>
        </div>

        <div className="ml-auto font-mono text-xs font-semibold text-slate-500">
          {filtered.length} of {threats.length} threats
        </div>
      </div>

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-12">
        {/* Threat List */}
        <div className="xl:col-span-6 space-y-3">
          {filtered.length === 0 ? (
            <div className="editorial-card rounded-xl p-8 text-center text-sm text-slate-500">
              No STRIDE threats match the active filter.
            </div>
          ) : (
            filtered.map((threat) => {
              const selected = activeThreat?.id === threat.id;
              return (
                <button
                  key={threat.id}
                  type="button"
                  onClick={() => onSelectThreat(threat.id)}
                  className={`w-full rounded-xl border p-4 text-left transition-all cursor-pointer ${
                    selected
                      ? 'border-blue-600 bg-white ring-2 ring-blue-600/15 shadow-md'
                      : 'border-slate-200 bg-white hover:border-blue-300 hover:shadow-xs'
                  }`}
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <span className="font-mono text-xs font-bold text-blue-700">{threat.id}</span>
                      <SeverityBadge severity={threat.severity} />
                      <StrideBadge stride={threat.stride} />
                    </div>
                    <StatusBadge status={threat.status} />
                  </div>
                  <h3 className="mt-2.5 font-display text-sm font-bold text-slate-900">
                    {threat.title}
                  </h3>
                  <div className="mt-2 flex flex-wrap items-center gap-3 text-xs text-slate-500">
                    <span className="font-medium text-slate-700">{threat.componentName}</span>
                    <span className="font-mono text-teal-700 font-semibold inline-flex items-center gap-1">
                      <FileCode2 className="h-3.5 w-3.5" />
                      {threat.functionName}
                    </span>
                    <span className="font-mono text-slate-500">{threat.cwe}</span>
                  </div>
                </button>
              );
            })
          )}
        </div>

        {/* Attack Tree & Mitigation Inspector */}
        <div className="xl:col-span-6">
          {activeThreat && (
            <div className="sticky top-24 editorial-card rounded-xl p-5 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="font-mono text-xs font-semibold text-blue-700">
                  {activeThreat.id} · {activeThreat.cwe} · {activeThreat.functionName}
                </span>
                <SeverityBadge severity={activeThreat.severity} />
              </div>

              <div>
                <h3 className="font-display text-lg font-bold text-slate-900">
                  {activeThreat.title}
                </h3>
                <p className="mt-1.5 text-xs leading-relaxed text-slate-600">
                  {activeThreat.description}
                </p>
              </div>

              {/* Attack Tree Visualizer */}
              {activeThreat.attackTree && (
                <div className="rounded-xl border border-slate-200 bg-slate-50 p-4 space-y-3">
                  <div className="flex items-center justify-between">
                    <span className="inline-flex items-center gap-1.5 font-mono text-xs font-bold text-rose-700">
                      <GitBranch className="h-4 w-4" />
                      Generated Attack Tree
                    </span>
                    <span className="rounded border border-rose-200 bg-rose-50 px-2 py-0.5 font-mono text-[10px] font-bold text-rose-700">
                      GATE: {activeThreat.attackTree.gate}
                    </span>
                  </div>

                  <div className="rounded-lg border border-rose-200 bg-white px-3.5 py-2.5 text-xs font-bold text-slate-900">
                    ROOT GOAL: {activeThreat.attackTree.rootGoal}
                  </div>

                  <div className="space-y-2.5 pl-4 border-l-2 border-slate-300">
                    {activeThreat.attackTree.branches.map((branch, bIdx) => (
                      <div
                        key={bIdx}
                        className="rounded-lg border border-slate-200 bg-white p-3 space-y-2"
                      >
                        <div className="flex items-center justify-between gap-2">
                          <span className="text-xs font-bold text-blue-700">
                            {branch.step}
                          </span>
                          <span className="rounded bg-slate-100 border border-slate-200 px-1.5 py-0.5 font-mono text-[10px] font-semibold text-slate-700">
                            {branch.gate}
                          </span>
                        </div>
                        <ul className="space-y-1 pl-3 border-l border-slate-200 text-[11px] text-slate-700">
                          {branch.leaves.map((leaf, lIdx) => (
                            <li key={lIdx} className="font-mono">
                              • {leaf}
                            </li>
                          ))}
                        </ul>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Recommended Mitigation */}
              <div className="rounded-lg border border-teal-200 bg-teal-50/70 p-3.5">
                <div className="flex items-center gap-2 font-mono text-xs font-bold text-teal-800">
                  <ShieldCheck className="h-4 w-4" />
                  Recommended Mitigation ({activeThreat.controlCode})
                </div>
                <p className="mt-1.5 text-xs leading-relaxed text-slate-700">
                  {activeThreat.mitigation}
                </p>
              </div>

              <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
                <div className="flex items-center gap-1.5">
                  {['Open', 'In Progress', 'Mitigated'].map((statusOpt) => (
                    <button
                      key={statusOpt}
                      type="button"
                      onClick={() => onUpdateThreatStatus(activeThreat.id, statusOpt)}
                      className={`rounded-lg border px-2.5 py-1.5 font-mono text-xs font-semibold cursor-pointer transition-colors ${
                        activeThreat.status === statusOpt
                          ? 'border-blue-600 bg-blue-50 text-blue-700'
                          : 'border-slate-200 bg-white text-slate-600 hover:bg-slate-50'
                      }`}
                    >
                      {statusOpt}
                    </button>
                  ))}
                </div>

                <button
                  type="button"
                  onClick={() => onJumpToValidation(activeThreat.id)}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-blue-600 px-3.5 py-2 font-mono text-xs font-semibold text-white hover:bg-blue-700 cursor-pointer transition-colors"
                >
                  <FlaskConical className="h-3.5 w-3.5" />
                  Open Validation Test
                </button>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
