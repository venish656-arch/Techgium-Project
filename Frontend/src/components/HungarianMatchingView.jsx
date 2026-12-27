import React, { useState } from 'react';
import { GitMerge, FileCode2, FileText, Eye, ArrowRight } from 'lucide-react';
import { ZoneBadge } from './Badges';
import { AnimatedNumber } from './AnimatedNumber';

export function HungarianMatchingView({ model, onSelectComponentAndView }) {
  const [artifactTab, setArtifactTab] = useState('firmware');

  return (
    <div className="space-y-6">
      {/* Header Summary with Realistic Hardware + CV Visuals */}
      <div className="editorial-card rounded-xl overflow-hidden grid grid-cols-1 lg:grid-cols-12">
        <div className="lg:col-span-8 p-6 flex flex-col justify-center">
          <div className="flex items-center gap-2 font-mono text-xs font-semibold uppercase tracking-wider text-blue-700">
            <GitMerge className="h-4 w-4" />
            Hungarian Algorithm Component-to-Firmware Matching
          </div>
          <h2 className="mt-1.5 font-display text-xl font-bold text-slate-900">
            Bipartite Assignment: Architecture &amp; AUTOSAR SWCs ↔ Embedded C/C++ Functions
          </h2>
          <p className="mt-1.5 text-sm leading-relaxed text-slate-600">
            Establishes optimal 1-to-1 traceability between extracted CV/ARXML components and static-analyzed C/C++ functions using symbol similarity, RTE port bindings, and callgraph proximity.
          </p>
        </div>
        <div className="lg:col-span-4 grid grid-cols-2 border-t lg:border-t-0 lg:border-l border-slate-200 bg-slate-50">
          <img
            src="/images/cv-blueprint.jpg"
            alt="CV Architecture Diagram Extraction"
            className="h-36 lg:h-full w-full object-cover border-r border-slate-200"
          />
          <img
            src="/images/ecu-hardware.jpg"
            alt="ECU Microcontroller Hardware"
            className="h-36 lg:h-full w-full object-cover"
          />
        </div>
      </div>

      {/* Hungarian Assignment Matrix Table */}
      <div className="editorial-card rounded-xl overflow-hidden">
        <div className="border-b border-slate-200 px-5 py-4 bg-slate-50/80 flex flex-wrap items-center justify-between gap-2">
          <h3 className="font-display text-sm font-bold text-slate-900">
            Optimal Matching Assignments ({model.hungarianMatches.length})
          </h3>
          <span className="font-mono text-xs font-medium text-slate-500">
            Algorithm: Munkres / Hungarian O(n³)
          </span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-200 bg-slate-50 font-mono text-[11px] uppercase text-slate-500">
              <tr>
                <th className="px-4 py-3.5">Architectural / ARXML Component</th>
                <th className="px-4 py-3.5">Zone</th>
                <th className="px-4 py-3.5">Signal / RTE Link</th>
                <th className="px-4 py-3.5">Matched Firmware Function</th>
                <th className="px-4 py-3.5">Static Analysis Notes</th>
                <th className="px-4 py-3.5">Confidence</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200 bg-white">
              {model.hungarianMatches.map((match) => {
                const comp = model.components.find((c) => c.id === match.componentId);
                const fn = model.firmwareFunctions.find((f) => f.id === match.functionId);
                if (!comp || !fn) return null;
                const pct = Math.round(match.confidence * 100);

                return (
                  <tr
                    key={`${comp.id}-${fn.id}`}
                    onClick={() => onSelectComponentAndView(comp.id)}
                    className="hover:bg-blue-50/40 transition-colors cursor-pointer"
                  >
                    <td className="px-4 py-4">
                      <div className="font-bold text-slate-900">{comp.name}</div>
                      <div className="font-mono text-[11px] text-slate-500 mt-0.5">{comp.source}</div>
                    </td>
                    <td className="px-4 py-4">
                      <ZoneBadge zone={comp.zone} />
                    </td>
                    <td className="px-4 py-4 font-mono text-[11px] font-medium text-blue-700">
                      <span className="inline-flex items-center gap-1">
                        <ArrowRight className="h-3 w-3 shrink-0" />
                        {match.signalLink}
                      </span>
                    </td>
                    <td className="px-4 py-4">
                      <div className="font-mono font-bold text-teal-700">{fn.name}</div>
                      <div className="font-mono text-[11px] text-slate-500 mt-0.5">{fn.file}</div>
                    </td>
                    <td className="px-4 py-4">
                      <div className="flex flex-wrap gap-1.5">
                        {fn.findings.map((finding) => (
                          <span
                            key={finding}
                            className="rounded border border-amber-200 bg-amber-50 px-2 py-0.5 font-mono text-[11px] font-medium text-amber-800"
                          >
                            {finding}
                          </span>
                        ))}
                      </div>
                    </td>
                    <td className="px-4 py-4">
                      <div className="flex items-center gap-2">
                        <div className="h-2 w-16 overflow-hidden rounded-full bg-slate-100">
                          <div
                            className="h-full rounded-full bg-blue-600"
                            style={{ width: `${pct}%` }}
                          />
                        </div>
                        <span className="font-mono font-bold text-blue-700">
                          <AnimatedNumber value={pct} suffix="%" />
                        </span>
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
      <div className="editorial-card rounded-xl overflow-hidden">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 px-5 py-3.5 bg-slate-50/80">
          <div className="font-display text-sm font-bold text-slate-900">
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
                  className={`inline-flex items-center gap-1.5 rounded-lg border px-3 py-1.5 font-mono text-xs font-semibold cursor-pointer transition-colors ${
                    active
                      ? 'border-blue-600 bg-blue-50 text-blue-700'
                      : 'border-slate-200 bg-white text-slate-600 hover:bg-slate-50'
                  }`}
                >
                  <Icon className="h-3.5 w-3.5" />
                  {tab.label}
                </button>
              );
            })}
          </div>
        </div>

        <div className="p-5 bg-white">
          {artifactTab === 'firmware' && (
            <div className="space-y-2.5">
              <div className="font-mono text-xs font-semibold text-blue-700">
                Source: {model.artifacts.firmwareFile}
              </div>
              <pre className="rounded-xl border border-slate-200 bg-slate-900 p-4 font-mono text-xs leading-relaxed text-slate-100 overflow-x-auto">
                {model.artifacts.firmwareSnippet}
              </pre>
            </div>
          )}

          {artifactTab === 'arxml' && (
            <div className="space-y-2.5">
              <div className="font-mono text-xs font-semibold text-blue-700">
                AUTOSAR Extract: {model.artifacts.arxmlFile}
              </div>
              <pre className="rounded-xl border border-slate-200 bg-slate-900 p-4 font-mono text-xs leading-relaxed text-slate-100 overflow-x-auto">
                {model.artifacts.arxmlSnippet}
              </pre>
            </div>
          )}

          {artifactTab === 'diagram' && (
            <div className="rounded-xl border border-slate-200 bg-slate-50 p-5 space-y-4">
              <div className="font-mono text-xs font-bold text-blue-700">
                Computer Vision Graph Extraction Summary
              </div>
              <p className="text-sm text-slate-700 leading-relaxed">{model.artifacts.diagramSummary}</p>
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-3 pt-1">
                {model.components.map((c) => (
                  <div key={c.id} className="rounded-lg border border-slate-200 bg-white p-3.5 text-xs">
                    <div className="font-mono text-[10px] font-semibold text-blue-600">{c.type}</div>
                    <div className="mt-1 font-bold text-slate-900">{c.name}</div>
                    <div className="mt-1 font-mono text-[11px] text-slate-500">{c.bus}</div>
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
