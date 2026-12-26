import React, { useState } from 'react';
import { STRIDE_CATEGORIES } from '../data/embeddedModels';
import { SeverityBadge, StatusBadge, StrideBadge } from './Badges';
import { ShieldCheck, FileCode2, GitBranch, FlaskConical } from 'lucide-react';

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
      <div className="flex flex-wrap items-center gap-3 rounded-xl border border-slate-800 bg-slate-900/75 p-4">
        <div>
          <label className="block font-mono text-[10px] uppercase text-slate-400 mb-1">
            STRIDE Category
          </label>
          <select
            value={strideFilter}
            onChange={(e) => setStrideFilter(e.target.value)}
            className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-xs text-slate-100 focus:border-cyan-400 focus:outline-none"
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
          <label className="block font-mono text-[10px] uppercase text-slate-400 mb-1">
            Severity
          </label>
          <select
            value={severityFilter}
            onChange={(e) => setSeverityFilter(e.target.value)}
            className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-xs text-slate-100 focus:border-cyan-400 focus:outline-none"
          >
            <option value="All">All Severities</option>
            <option value="Critical">Critical</option>
            <option value="High">High</option>
            <option value="Medium">Medium</option>
            <option value="Low">Low</option>
          </select>
        </div>

        <div>
          <label className="block font-mono text-[10px] uppercase text-slate-400 mb-1">
            Status
          </label>
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="rounded-lg border border-slate-700 bg-slate-950 px-3 py-1.5 text-xs text-slate-100 focus:border-cyan-400 focus:outline-none"
          >
            <option value="All">All Statuses</option>
            <option value="Open">Open</option>
            <option value="In Progress">In Progress</option>
            <option value="Mitigated">Mitigated</option>
          </select>
        </div>

        <div className="ml-auto font-mono text-xs text-slate-400">
          {filtered.length} of {threats.length} threats
        </div>
      </div>

      <div className="grid grid-cols-1 gap-6 xl:grid-cols-12">
        {/* Threat List */}
        <div className="xl:col-span-6 space-y-2.5">
          {filtered.length === 0 ? (
            <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-8 text-center text-sm text-slate-400">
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
                      ? 'border-cyan-400 bg-slate-900 shadow-[0_0_0_1px_rgba(34,211,238,0.3)]'
                      : 'border-slate-800 bg-slate-900/60 hover:border-slate-700 hover:bg-slate-900'
                  }`}
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <span className="font-mono text-xs text-cyan-400">{threat.id}</span>
                      <SeverityBadge severity={threat.severity} />
                      <StrideBadge stride={threat.stride} />
                    </div>
                    <StatusBadge status={threat.status} />
                  </div>
                  <h3 className="mt-2 font-display text-sm font-semibold text-white">
                    {threat.title}
                  </h3>
                  <div className="mt-2 flex flex-wrap items-center gap-3 text-xs text-slate-400">
                    <span>{threat.componentName}</span>
                    <span className="font-mono text-emerald-300/90 inline-flex items-center gap-1">
                      <FileCode2 className="h-3.5 w-3.5" />
                      {threat.functionName}
                    </span>
                    <span className="font-mono text-slate-400">{threat.cwe}</span>
                  </div>
                </button>
              );
            })
          )}
        </div>

        {/* Attack Tree & Mitigation Inspector */}
        <div className="xl:col-span-6">
          {activeThreat && (
            <div className="sticky top-24 rounded-xl border border-slate-800 bg-slate-900/90 p-5 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="font-mono text-xs text-cyan-400">
                  {activeThreat.id} · {activeThreat.cwe} · {activeThreat.functionName}
                </span>
                <SeverityBadge severity={activeThreat.severity} />
              </div>

              <div>
                <h3 className="font-display text-lg font-bold text-white">
                  {activeThreat.title}
                </h3>
                <p className="mt-1.5 text-xs leading-relaxed text-slate-300">
                  {activeThreat.description}
                </p>
              </div>

              {/* Attack Tree Visualizer */}
              {activeThreat.attackTree && (
                <div className="rounded-xl border border-slate-800 bg-slate-950/90 p-4 space-y-3">
                  <div className="flex items-center justify-between">
                    <span className="inline-flex items-center gap-1.5 font-mono text-xs font-semibold text-rose-300">
                      <GitBranch className="h-4 w-4" />
                      Generated Attack Tree
                    </span>
                    <span className="rounded border border-rose-500/40 bg-rose-500/15 px-2 py-0.5 font-mono text-[10px] font-semibold text-rose-200">
                      GATE: {activeThreat.attackTree.gate}
                    </span>
                  </div>

                  <div className="rounded-lg border border-rose-500/35 bg-rose-500/10 px-3 py-2 text-xs font-semibold text-white">
                    ROOT GOAL: {activeThreat.attackTree.rootGoal}
                  </div>

                  <div className="space-y-2.5 pl-4 border-l-2 border-slate-800">
                    {activeThreat.attackTree.branches.map((branch, bIdx) => (
                      <div
                        key={bIdx}
                        className="rounded-lg border border-slate-800 bg-slate-900/80 p-3 space-y-2"
                      >
                        <div className="flex items-center justify-between gap-2">
                          <span className="text-xs font-semibold text-cyan-200">
                            {branch.step}
                          </span>
                          <span className="rounded bg-slate-800 px-1.5 py-0.5 font-mono text-[10px] text-slate-300">
                            {branch.gate}
                          </span>
                        </div>
                        <ul className="space-y-1 pl-3 border-l border-slate-700 text-[11px] text-slate-300">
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
              <div className="rounded-lg border border-emerald-500/30 bg-emerald-500/8 p-3.5">
                <div className="flex items-center gap-2 font-mono text-xs font-semibold text-emerald-300">
                  <ShieldCheck className="h-4 w-4" />
                  Recommended Mitigation ({activeThreat.controlCode})
                </div>
                <p className="mt-1.5 text-xs leading-relaxed text-slate-200">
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
                      className={`rounded-lg border px-2.5 py-1.5 text-xs font-semibold cursor-pointer transition-colors ${
                        activeThreat.status === statusOpt
                          ? 'border-cyan-400 bg-cyan-500/15 text-cyan-200'
                          : 'border-slate-700 bg-slate-950 text-slate-400 hover:text-slate-200'
                      }`}
                    >
                      {statusOpt}
                    </button>
                  ))}
                </div>

                <button
                  type="button"
                  onClick={() => onJumpToValidation(activeThreat.id)}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-cyan-500 px-3 py-1.5 text-xs font-semibold text-slate-950 hover:bg-cyan-400 cursor-pointer"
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
