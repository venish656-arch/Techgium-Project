import React, { useState } from 'react';
import { STRIDE_CATEGORIES } from '../data/mockProject';
import { SeverityBadge, StatusBadge, StrideBadge } from './Badges';
import { ShieldCheck, FileCode2, GitBranch, FlaskConical, AlertCircle, RotateCcw } from 'lucide-react';

export function StrideAttackTreeView({
  project,
  selectedThreatId,
  onSelectThreat,
  onUpdateThreatStatus,
  onJumpToValidation,
  searchQuery = '',
  onClearSearch,
}) {
  const [strideFilter, setStrideFilter] = useState('All');
  const [severityFilter, setSeverityFilter] = useState('All');
  const [statusFilter, setStatusFilter] = useState('All');
  const [caseFilter, setCaseFilter] = useState('All');

  if (!project.plan) {
    return (
      <div className="editorial-card rounded-xl p-10 text-center space-y-2">
        <AlertCircle className="mx-auto h-8 w-8 text-amber-600" />
        <h3 className="font-display text-base font-bold text-slate-900">
          Source Analysis Required
        </h3>
        <p className="text-xs text-slate-600">
          Confirm the architecture and run Source Analysis to generate STRIDE design reviews and 1–25 risk scores.
        </p>
      </div>
    );
  }

  const threats = project.plan.threats || [];
  const interfaces = project.architecture?.interfaces || [];
  const functions = project.plan.functions || [];
  const components = project.architecture?.components || [];

  const filtered = threats.filter((t) => {
    if (strideFilter !== 'All' && t.stride !== strideFilter) return false;
    if (severityFilter !== 'All' && t.severity !== severityFilter) return false;
    if (statusFilter !== 'All' && t.status !== statusFilter) return false;
    if (caseFilter === 'Validation' && !t.has_validation_case) return false;
    if (caseFilter === 'ReviewOnly' && t.has_validation_case) return false;

    if (searchQuery.trim()) {
      const q = searchQuery.toLowerCase();
      const iface = interfaces.find((i) => i.id === t.interface_id);
      const fn = functions.find((f) => f.id === t.function_id);
      const comp = components.find((c) => c.id === t.component_id);
      const hay = `${t.id} ${t.title} ${t.cwe} ${t.stride} ${iface?.name || ''} ${fn?.name || ''} ${comp?.name || ''}`.toLowerCase();
      if (!hay.includes(q)) return false;
    }
    return true;
  });

  // Strict fix: when filtered is empty, activeThreat MUST be null
  const activeThreat =
    filtered.length === 0
      ? null
      : filtered.find((t) => t.id === selectedThreatId) || filtered[0];

  const resetAllFilters = () => {
    setStrideFilter('All');
    setSeverityFilter('All');
    setStatusFilter('All');
    setCaseFilter('All');
    if (onClearSearch) onClearSearch();
  };

  const activeIface = activeThreat
    ? interfaces.find((i) => i.id === activeThreat.interface_id)
    : null;
  const activeFn = activeThreat?.function_id
    ? functions.find((f) => f.id === activeThreat.function_id)
    : null;

  return (
    <div className="space-y-5">
      {/* Filter Bar */}
      <div className="editorial-card flex flex-wrap items-center gap-3.5 rounded-xl p-4">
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
            <option value="Critical">Critical (17–25)</option>
            <option value="High">High (10–16)</option>
            <option value="Medium">Medium (5–9)</option>
            <option value="Low">Low (1–4)</option>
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

        <div>
          <label className="block font-mono text-[10px] font-semibold uppercase text-slate-500 mb-1">
            Validation Scope
          </label>
          <select
            value={caseFilter}
            onChange={(e) => setCaseFilter(e.target.value)}
            className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-1.5 font-mono text-xs text-slate-900 focus:border-blue-600 focus:bg-white focus:outline-none"
          >
            <option value="All">All Items</option>
            <option value="Validation">Has Validation Case</option>
            <option value="ReviewOnly">Review-Only (Untested)</option>
          </select>
        </div>

        <div className="ml-auto font-mono text-xs font-semibold text-slate-600">
          {filtered.length} of {threats.length} items
        </div>
      </div>

      {filtered.length === 0 ? (
        <div className="editorial-card rounded-xl p-10 text-center space-y-3">
          <p className="font-display text-base font-bold text-slate-900">
            No matching threats found
          </p>
          <p className="text-xs text-slate-600">
            Adjust your search query or filter criteria to view STRIDE design reviews.
          </p>
          <button
            type="button"
            onClick={resetAllFilters}
            className="inline-flex items-center gap-1.5 rounded-lg border border-blue-200 bg-blue-50 px-4 py-2 font-mono text-xs font-semibold text-blue-700 hover:bg-blue-100 cursor-pointer"
          >
            <RotateCcw className="h-3.5 w-3.5" />
            Reset Filters
          </button>
        </div>
      ) : (
        <div className="grid grid-cols-1 gap-6 xl:grid-cols-12">
          {/* Threat List */}
          <div className="xl:col-span-6 space-y-3">
            {filtered.map((threat) => {
              const selected = activeThreat?.id === threat.id;
              const iface = interfaces.find((i) => i.id === threat.interface_id);
              const fn = threat.function_id
                ? functions.find((f) => f.id === threat.function_id)
                : null;

              return (
                <button
                  key={threat.id}
                  type="button"
                  onClick={() => onSelectThreat(threat.id)}
                  className={`w-full rounded-xl border p-4 text-left transition-all cursor-pointer ${
                    selected
                      ? 'border-blue-600 bg-white ring-2 ring-blue-600/15 shadow-md'
                      : 'border-slate-200 bg-white hover:border-blue-300'
                  }`}
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-mono text-xs font-bold text-blue-700">{threat.id}</span>
                      <SeverityBadge severity={threat.severity} />
                      <StrideBadge stride={threat.stride} />
                      <span
                        className={`rounded border px-2 py-0.5 font-mono text-[10px] font-semibold ${
                          threat.has_validation_case
                            ? 'border-teal-200 bg-teal-50 text-teal-700'
                            : 'border-slate-200 bg-slate-100 text-slate-600'
                        }`}
                      >
                        {threat.has_validation_case ? 'Validation Case' : 'Review-Only'}
                      </span>
                    </div>
                    <StatusBadge status={threat.status} />
                  </div>

                  <h3 className="mt-2.5 font-display text-sm font-bold text-slate-900">
                    {threat.title}
                  </h3>

                  <div className="mt-2 flex flex-wrap items-center gap-3 font-mono text-[11px] text-slate-600">
                    <span>Interface: <strong className="text-slate-900">{iface?.name || threat.interface_id}</strong></span>
                    <span>L:{threat.likelihood} × I:{threat.impact} = <strong className="text-rose-700">{threat.risk_score}/25</strong></span>
                    {fn && (
                      <span className="text-teal-700 font-semibold inline-flex items-center gap-1">
                        <FileCode2 className="h-3 w-3" />
                        {fn.name}()
                      </span>
                    )}
                  </div>
                </button>
              );
            })}
          </div>

          {/* Attack Tree & Risk Inspector */}
          <div className="xl:col-span-6">
            {activeThreat && (
              <div className="sticky top-24 editorial-card rounded-xl p-5 space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="font-mono text-xs font-semibold text-blue-700">
                    {activeThreat.id} · {activeThreat.cwe} · {activeIface?.name || activeThreat.interface_id}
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

                {/* Risk Breakdown (1-25) */}
                <div className="grid grid-cols-3 gap-2.5 rounded-lg border border-slate-200 bg-slate-50 p-3 font-mono text-xs">
                  <div>
                    <div className="text-[10px] uppercase text-slate-500">Likelihood</div>
                    <div className="font-bold text-slate-900">{activeThreat.likelihood} / 5</div>
                  </div>
                  <div>
                    <div className="text-[10px] uppercase text-slate-500">Impact</div>
                    <div className="font-bold text-slate-900">{activeThreat.impact} / 5</div>
                  </div>
                  <div>
                    <div className="text-[10px] uppercase text-slate-500">Risk Score</div>
                    <div className="font-bold text-rose-700">{activeThreat.risk_score} / 25</div>
                  </div>
                </div>

                {activeThreat.attack_tree && (
                  <div className="rounded-xl border border-slate-200 bg-slate-50 p-4 space-y-3">
                    <div className="flex items-center justify-between">
                      <span className="inline-flex items-center gap-1.5 font-mono text-xs font-bold text-rose-700">
                        <GitBranch className="h-4 w-4" />
                        Attack Tree
                      </span>
                      <span className="rounded border border-rose-200 bg-rose-50 px-2 py-0.5 font-mono text-[10px] font-bold text-rose-700">
                        GATE: {activeThreat.attack_tree.gate}
                      </span>
                    </div>

                    <div className="rounded-lg border border-rose-200 bg-white px-3.5 py-2 text-xs font-bold text-slate-900">
                      ROOT GOAL: {activeThreat.attack_tree.root_goal}
                    </div>

                    <div className="space-y-2 pl-4 border-l-2 border-slate-300">
                      {activeThreat.attack_tree.branches.map((branch, bIdx) => (
                        <div key={bIdx} className="rounded-lg border border-slate-200 bg-white p-3 space-y-1.5">
                          <div className="flex items-center justify-between gap-2">
                            <span className="text-xs font-bold text-blue-700">{branch.step}</span>
                            <span className="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-[10px] font-semibold text-slate-700">
                              {branch.gate}
                            </span>
                          </div>
                          <ul className="space-y-1 pl-3 border-l border-slate-200 font-mono text-[11px] text-slate-700">
                            {branch.leaves.map((leaf, lIdx) => (
                              <li key={lIdx}>• {leaf}</li>
                            ))}
                          </ul>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                <div className="rounded-lg border border-teal-200 bg-teal-50/70 p-3.5">
                  <div className="flex items-center gap-2 font-mono text-xs font-bold text-teal-800">
                    <ShieldCheck className="h-4 w-4" />
                    Recommended Mitigation ({activeThreat.control_code})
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

                  {activeThreat.has_validation_case ? (
                    <button
                      type="button"
                      onClick={() => onJumpToValidation(activeThreat.id)}
                      className="inline-flex items-center gap-1.5 rounded-lg bg-blue-600 px-3.5 py-2 font-mono text-xs font-semibold text-white hover:bg-blue-700 cursor-pointer"
                    >
                      <FlaskConical className="h-3.5 w-3.5" />
                      View Validation Case
                    </button>
                  ) : (
                    <span className="font-mono text-xs text-slate-500">
                      Review-Only (UNTESTED)
                    </span>
                  )}
                </div>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
