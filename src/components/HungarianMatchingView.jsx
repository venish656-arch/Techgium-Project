import React, { useState } from 'react';
import { GitMerge, FileCode2, FileText, Eye, ArrowRight } from 'lucide-react';
import { ZoneBadge } from './Badges';

export function HungarianMatchingView({ model, onSelectComponentAndView }) {
  const [artifactTab, setArtifactTab] = useState('firmware');

  return (
    <div className="space-y-6">
      {/* Header Summary */}
      <div className="rounded-xl border border-slate-800 bg-slate-900/75 p-5">
        <div className="flex items-center gap-2 font-mono text-xs uppercase tracking-wider text-cyan-400">
          <GitMerge className="h-4 w-4" />
          Hungarian Algorithm Component-to-Firmware Matching
        </div>
        <h2 className="mt-1 font-display text-lg font-bold text-white">
          Bipartite Assignment: Architecture &amp; AUTOSAR SWCs ↔ Embedded C/C++ Functions
        </h2>
        <p className="mt-1 text-xs leading-relaxed text-slate-400">
          Establishes optimal 1-to-1 traceability between extracted CV/ARXML components and static-analyzed C/C++ functions using symbol similarity, RTE port bindings, and callgraph proximity.
        </p>
      </div>

      {/* Hungarian Assignment Matrix Table */}
      <div className="rounded-xl border border-slate-800 bg-slate-900/75 overflow-hidden">
        <div className="border-b border-slate-800 px-5 py-3.5 bg-slate-950/70 flex items-center justify-between">
          <h3 className="font-display text-sm font-semibold text-white">
            Optimal Matching Assignments ({model.hungarianMatches.length})
          </h3>
          <span className="font-mono text-xs text-slate-400">
            Algorithm: Munkres / Hungarian O(n³)
          </span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-800 bg-slate-950/50 font-mono text-[11px] uppercase text-slate-400">
              <tr>
                <th className="px-4 py-3">Architectural / ARXML Component</th>
                <th className="px-4 py-3">Zone</th>
                <th className="px-4 py-3">Signal / RTE Link</th>
                <th className="px-4 py-3">Matched Firmware Function</th>
                <th className="px-4 py-3">Static Analysis Notes</th>
                <th className="px-4 py-3">Confidence</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/80">
              {model.hungarianMatches.map((match) => {
                const comp = model.components.find((c) => c.id === match.componentId);
                const fn = model.firmwareFunctions.find((f) => f.id === match.functionId);
                if (!comp || !fn) return null;
                const pct = Math.round(match.confidence * 100);

                return (
                  <tr
                    key={`${comp.id}-${fn.id}`}
                    onClick={() => onSelectComponentAndView(comp.id)}
                    className="hover:bg-slate-800/50 transition-colors cursor-pointer"
                  >
                    <td className="px-4 py-3.5">
                      <div className="font-semibold text-white">{comp.name}</div>
                      <div className="font-mono text-[11px] text-slate-400">{comp.source}</div>
                    </td>
                    <td className="px-4 py-3.5">
                      <ZoneBadge zone={comp.zone} />
                    </td>
                    <td className="px-4 py-3.5 font-mono text-[11px] text-cyan-300">
                      <span className="inline-flex items-center gap-1">
                        <ArrowRight className="h-3 w-3 shrink-0" />
                        {match.signalLink}
                      </span>
                    </td>
                    <td className="px-4 py-3.5">
                      <div className="font-mono font-semibold text-emerald-300">{fn.name}</div>
                      <div className="font-mono text-[11px] text-slate-400">{fn.file}</div>
                    </td>
                    <td className="px-4 py-3.5">
                      <div className="flex flex-wrap gap-1.5">
                        {fn.findings.map((finding) => (
                          <span
                            key={finding}
                            className="rounded border border-amber-500/30 bg-amber-500/10 px-2 py-0.5 text-[11px] text-amber-200"
                          >
                            {finding}
                          </span>
                        ))}
                      </div>
                    </td>
                    <td className="px-4 py-3.5">
                      <div className="flex items-center gap-2">
                        <div className="h-1.5 w-16 overflow-hidden rounded-full bg-slate-800">
                          <div
                            className="h-full rounded-full bg-cyan-400"
                            style={{ width: `${pct}%` }}
                          />
                        </div>
                        <span className="font-mono font-semibold text-cyan-300">{pct}%</span>
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>

      {/* Ingested Engineering Artifacts Inspector */}
      <div className="rounded-xl border border-slate-800 bg-slate-900/75 overflow-hidden">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-800 px-5 py-3 bg-slate-950/70">
          <div className="font-display text-sm font-semibold text-white">
            Ingested Engineering Artifacts
          </div>
          <div className="flex flex-wrap gap-1.5">
            {[
              { id: 'firmware', label: 'C/C++ Firmware AST', icon: FileCode2 },
              { id: 'arxml', label: 'AUTOSAR XML (.arxml)', icon: FileText },
              { id: 'diagram', label: 'CV Architecture Extraction', icon: Eye },
            ].map((tab) => {
              const Icon = tab.icon;
              const active = artifactTab === tab.id;
              return (
                <button
                  key={tab.id}
                  type="button"
                  onClick={() => setArtifactTab(tab.id)}
                  className={`inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-1.5 text-xs font-medium cursor-pointer transition-colors ${
                    active
                      ? 'border-cyan-400 bg-cyan-500/15 text-cyan-200'
                      : 'border-slate-700 bg-slate-900 text-slate-300 hover:bg-slate-800'
                  }`}
                >
                  <Icon className="h-3.5 w-3.5" />
                  {tab.label}
                </button>
              );
            })}
          </div>
        </div>

        <div className="p-5">
          {artifactTab === 'firmware' && (
            <div className="space-y-2">
              <div className="font-mono text-xs text-cyan-300">
                Source: {model.artifacts.firmwareFile}
              </div>
              <pre className="rounded-xl border border-slate-800 bg-slate-950 p-4 font-mono text-xs leading-relaxed text-slate-200 overflow-x-auto">
                {model.artifacts.firmwareSnippet}
              </pre>
            </div>
          )}

          {artifactTab === 'arxml' && (
            <div className="space-y-2">
              <div className="font-mono text-xs text-cyan-300">
                AUTOSAR Extract: {model.artifacts.arxmlFile}
              </div>
              <pre className="rounded-xl border border-slate-800 bg-slate-950 p-4 font-mono text-xs leading-relaxed text-slate-200 overflow-x-auto">
                {model.artifacts.arxmlSnippet}
              </pre>
            </div>
          )}

          {artifactTab === 'diagram' && (
            <div className="rounded-xl border border-slate-800 bg-slate-950 p-4 space-y-3">
              <div className="font-mono text-xs text-cyan-300">
                Computer Vision Graph Extraction Summary
              </div>
              <p className="text-sm text-slate-200">{model.artifacts.diagramSummary}</p>
              <div className="grid grid-cols-1 gap-2 sm:grid-cols-3 pt-2">
                {model.components.map((c) => (
                  <div key={c.id} className="rounded-lg border border-slate-800 bg-slate-900/70 p-3 text-xs">
                    <div className="font-mono text-[10px] text-cyan-400">{c.type}</div>
                    <div className="mt-0.5 font-semibold text-white">{c.name}</div>
                    <div className="mt-1 font-mono text-[11px] text-slate-400">{c.bus}</div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
