import React from 'react';
import { GitMerge, AlertCircle } from 'lucide-react';
import { MatchStatusBadge } from './Badges';
import { AnimatedNumber } from './AnimatedNumber';

export function HungarianMatchingView({ project, onSelectInterfaceComponent, searchQuery = '' }) {
  const interfaces = project?.architecture?.interfaces || [];
  const functions = project?.plan?.functions || [];
  const mappings = project?.plan?.mappings || [];

  if (!project.plan) {
    return (
      <div className="editorial-card rounded-xl p-10 text-center space-y-2">
        <AlertCircle className="mx-auto h-8 w-8 text-amber-600" />
        <h3 className="font-display text-base font-bold text-slate-900">
          Source Analysis Required
        </h3>
        <p className="text-xs text-slate-600">
          Confirm the extracted architecture and run Source Analysis to compute Hungarian interface-to-function matching.
        </p>
      </div>
    );
  }

  // Always include all interfaces, even if unmatched
  const rows = interfaces.map((iface) => {
    const mapping = mappings.find((m) => m.interface_id === iface.id);
    const fn = mapping?.function_id
      ? functions.find((f) => f.id === mapping.function_id)
      : null;
    const similarityPct = mapping ? Math.round((mapping.similarity || 0) * 100) : 0;
    const status = mapping?.status || 'UNMATCHED';

    return {
      iface,
      fn,
      similarityPct,
      status,
    };
  });

  const q = searchQuery.trim().toLowerCase();
  const filteredRows = q
    ? rows.filter((r) =>
        `${r.iface.name} ${r.fn?.name || ''} ${r.fn?.filename || ''} ${r.status}`
          .toLowerCase()
          .includes(q)
      )
    : rows;

  return (
    <div className="space-y-6">
      <div className="editorial-card rounded-xl p-6">
        <div className="flex items-center gap-2 font-mono text-xs font-semibold uppercase tracking-wider text-blue-700">
          <GitMerge className="h-4 w-4" />
          Step 6 · Hungarian Interface-to-Function Matching
        </div>
        <h2 className="mt-1.5 font-display text-xl font-bold text-slate-900">
          Bipartite Assignment: Architecture Interfaces ↔ Source Code Functions
        </h2>
        <p className="mt-1.5 text-xs sm:text-sm leading-relaxed text-slate-600">
          Statuses: <strong className="text-teal-700">MATCHED (≥ 75%)</strong> ·{' '}
          <strong className="text-amber-700">REVIEW (50%–74%)</strong> ·{' '}
          <strong className="text-rose-700">UNMATCHED (&lt; 50% or no eligible function)</strong>.
          Unmatched interfaces remain visible for design review.
        </p>
      </div>

      <div className="editorial-card rounded-xl overflow-hidden">
        <div className="border-b border-slate-200 px-5 py-3.5 bg-slate-50/80 flex flex-wrap items-center justify-between gap-2">
          <h3 className="font-display text-sm font-bold text-slate-900">
            Interface Mappings ({filteredRows.length} of {rows.length})
          </h3>
          <span className="font-mono text-xs text-slate-500">
            {functions.length} parsed source functions
          </span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-200 bg-slate-50 font-mono text-[11px] uppercase text-slate-500">
              <tr>
                <th className="px-4 py-3.5">Interface Name</th>
                <th className="px-4 py-3.5">Matched Function Name</th>
                <th className="px-4 py-3.5">Source Filename</th>
                <th className="px-4 py-3.5">Line #</th>
                <th className="px-4 py-3.5">Similarity</th>
                <th className="px-4 py-3.5">Matching Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200 bg-white">
              {filteredRows.length === 0 ? (
                <tr>
                  <td colSpan={6} className="px-4 py-8 text-center text-slate-500">
                    No matching interface mappings found.
                  </td>
                </tr>
              ) : (
                filteredRows.map(({ iface, fn, similarityPct, status }) => (
                  <tr
                    key={iface.id}
                    onClick={() => onSelectInterfaceComponent(iface.target_id)}
                    className="hover:bg-blue-50/40 transition-colors cursor-pointer"
                  >
                    <td className="px-4 py-3.5">
                      <div className="font-bold text-slate-900">{iface.name}</div>
                      <div className="font-mono text-[11px] text-slate-500">
                        {iface.protocol} · {iface.direction}
                      </div>
                    </td>
                    <td className="px-4 py-3.5 font-mono font-bold text-teal-700">
                      {fn ? `${fn.name}()` : <span className="text-slate-400 font-normal">—</span>}
                    </td>
                    <td className="px-4 py-3.5 font-mono text-slate-700">
                      {fn ? fn.filename : <span className="text-slate-400">—</span>}
                    </td>
                    <td className="px-4 py-3.5 font-mono text-slate-700">
                      {fn ? fn.line_number : <span className="text-slate-400">—</span>}
                    </td>
                    <td className="px-4 py-3.5">
                      <div className="flex items-center gap-2">
                        <div className="h-2 w-16 overflow-hidden rounded-full bg-slate-100">
                          <div
                            className={`h-full rounded-full ${
                              status === 'MATCHED'
                                ? 'bg-teal-600'
                                : status === 'REVIEW'
                                  ? 'bg-amber-500'
                                  : 'bg-rose-500'
                            }`}
                            style={{ width: `${similarityPct}%` }}
                          />
                        </div>
                        <span className="font-mono font-bold text-slate-900">
                          <AnimatedNumber value={similarityPct} suffix="%" />
                        </span>
                      </div>
                    </td>
                    <td className="px-4 py-3.5">
                      <MatchStatusBadge status={status} />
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
