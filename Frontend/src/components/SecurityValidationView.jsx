import React from 'react';
import { FlaskConical, Play, AlertCircle, RefreshCw } from 'lucide-react';
import { VerdictBadge } from './Badges';
import { AnimatedNumber } from './AnimatedNumber';

export function SecurityValidationView({
  project,
  metrics,
  selectedThreatFilterId,
  onClearThreatFilter,
  onRunValidation,
  isValidating,
  searchQuery = '',
}) {
  if (!project.plan) {
    return (
      <div className="editorial-card rounded-xl p-10 text-center space-y-2">
        <AlertCircle className="mx-auto h-8 w-8 text-amber-600" />
        <h3 className="font-display text-base font-bold text-slate-900">
          Validation Locked Until Source Analysis Completes
        </h3>
        <p className="text-xs text-slate-600">
          Confirm architecture and run Source Analysis first to generate T4 validation cases.
        </p>
      </div>
    );
  }

  const cases = project.plan.cases || [];
  const threats = project.plan.threats || [];
  const results = project.validation?.results || [];

  // Combine planned cases + review-only UNTESTED items
  const caseRows = cases.map((c) => {
    const res = results.find((r) => r.case_id === c.case_id);
    const threat = threats.find((t) => t.id === c.threat_id);
    return {
      case_id: c.case_id,
      policy: c.policy,
      threat_id: c.threat_id,
      threat_title: threat?.title || c.title,
      expected_outcome: c.expected_outcome,
      actual_outcome: res ? res.actual_outcome : '—',
      verdict: res ? res.verdict : 'UNTESTED',
      evidence: res ? res.evidence : 'Validation has not been executed yet.',
      duration_ms: res ? `${res.duration_ms} ms` : '—',
    };
  });

  const untestedReviews = threats
    .filter((t) => !t.has_validation_case)
    .map((t) => ({
      case_id: '—',
      policy: 'REVIEW_ONLY',
      threat_id: t.id,
      threat_title: t.title,
      expected_outcome: '—',
      actual_outcome: '—',
      verdict: 'UNTESTED',
      evidence: 'Design review item without a corresponding automated validation case.',
      duration_ms: '—',
    }));

  const allRows = [...caseRows, ...untestedReviews];

  const q = searchQuery.trim().toLowerCase();
  const filteredRows = allRows.filter((row) => {
    if (selectedThreatFilterId && row.threat_id !== selectedThreatFilterId) return false;
    if (q) {
      const hay = `${row.case_id} ${row.policy} ${row.threat_id} ${row.threat_title} ${row.verdict} ${row.evidence}`.toLowerCase();
      if (!hay.includes(q)) return false;
    }
    return true;
  });

  return (
    <div className="space-y-5">
      {/* Header */}
      <div className="editorial-card rounded-xl p-6 flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="flex items-center gap-2 font-mono text-xs font-semibold uppercase tracking-wider text-blue-700">
            <FlaskConical className="h-4 w-4" />
            Step 8–9 · T4 Simulated Validation &amp; Evidence
          </div>
          <h2 className="mt-1 font-display text-xl font-bold text-slate-900">
            Policy Validation Results ({cases.length} Cases · {untestedReviews.length} Untested Reviews)
          </h2>
          <p className="mt-1 text-xs sm:text-sm text-slate-600">
            PASS when expected and observed outcomes match (including REJECT when rejection is expected).
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          {selectedThreatFilterId && (
            <button
              type="button"
              onClick={onClearThreatFilter}
              className="rounded-lg border border-slate-200 bg-white px-3.5 py-2 font-mono text-xs font-semibold text-slate-700 hover:bg-slate-50 cursor-pointer"
            >
              Show All Cases
            </button>
          )}
          <button
            type="button"
            onClick={onRunValidation}
            disabled={isValidating || cases.length === 0}
            className="inline-flex items-center gap-2 rounded-lg bg-blue-600 px-4 py-2.5 font-mono text-xs font-semibold text-white shadow-sm hover:bg-blue-700 disabled:opacity-50 cursor-pointer transition-colors"
          >
            {isValidating ? (
              <RefreshCw className="h-4 w-4 animate-spin" />
            ) : (
              <Play className="h-4 w-4" />
            )}
            {isValidating ? 'Running Validation...' : 'Run Simulated Validation'}
          </button>
        </div>
      </div>

      {/* Verdict Summary Strip */}
      <div className="grid grid-cols-2 gap-4 sm:grid-cols-4">
        <div className="editorial-card rounded-xl p-4">
          <div className="font-mono text-[11px] font-semibold uppercase text-slate-500">PASS</div>
          <div className="mt-1 font-display text-2xl font-bold text-teal-700">
            <AnimatedNumber value={metrics.passCount} />
          </div>
        </div>
        <div className="editorial-card rounded-xl p-4">
          <div className="font-mono text-[11px] font-semibold uppercase text-slate-500">FAIL</div>
          <div className="mt-1 font-display text-2xl font-bold text-rose-700">
            <AnimatedNumber value={metrics.failCount} />
          </div>
        </div>
        <div className="editorial-card rounded-xl p-4">
          <div className="font-mono text-[11px] font-semibold uppercase text-slate-500">ERROR</div>
          <div className="mt-1 font-display text-2xl font-bold text-amber-700">
            <AnimatedNumber value={metrics.errorCount} />
          </div>
        </div>
        <div className="editorial-card rounded-xl p-4">
          <div className="font-mono text-[11px] font-semibold uppercase text-slate-500">UNTESTED</div>
          <div className="mt-1 font-display text-2xl font-bold text-slate-700">
            <AnimatedNumber value={metrics.untestedCount} />
          </div>
        </div>
      </div>

      {/* Validation Table */}
      <div className="editorial-card rounded-xl overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-200 bg-slate-50 font-mono text-[11px] uppercase text-slate-500">
              <tr>
                <th className="px-4 py-3.5">Case ID</th>
                <th className="px-4 py-3.5">Policy</th>
                <th className="px-4 py-3.5">Associated Threat / Review</th>
                <th className="px-4 py-3.5">Expected</th>
                <th className="px-4 py-3.5">Actual</th>
                <th className="px-4 py-3.5">Verdict</th>
                <th className="px-4 py-3.5">Evidence / Explanation</th>
                <th className="px-4 py-3.5">Duration</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200 bg-white">
              {filteredRows.length === 0 ? (
                <tr>
                  <td colSpan={8} className="px-4 py-8 text-center text-slate-500">
                    No validation cases match the current filter.
                  </td>
                </tr>
              ) : (
                filteredRows.map((row, idx) => (
                  <tr key={`${row.case_id}-${row.threat_id}-${idx}`} className="hover:bg-blue-50/30">
                    <td className="px-4 py-3.5 font-mono font-bold text-blue-700">{row.case_id}</td>
                    <td className="px-4 py-3.5 font-mono font-semibold text-slate-800">{row.policy}</td>
                    <td className="px-4 py-3.5">
                      <span className="font-mono font-bold text-blue-700 mr-1.5">{row.threat_id}</span>
                      <span className="text-slate-800 font-medium">{row.threat_title}</span>
                    </td>
                    <td className="px-4 py-3.5 font-mono font-semibold text-slate-700">
                      {row.expected_outcome}
                    </td>
                    <td className="px-4 py-3.5 font-mono font-semibold text-slate-900">
                      {row.actual_outcome}
                    </td>
                    <td className="px-4 py-3.5">
                      <VerdictBadge verdict={row.verdict} />
                    </td>
                    <td className="px-4 py-3.5 text-slate-600 max-w-xs leading-relaxed">
                      {row.evidence}
                    </td>
                    <td className="px-4 py-3.5 font-mono text-slate-600 whitespace-nowrap">
                      {row.duration_ms}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
