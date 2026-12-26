import React, { useState } from 'react';
import { Download, Copy, Check, FileCode2 } from 'lucide-react';
import { generateMarkdownReport } from '../utils/analyzer';
import { SeverityBadge, TestResultBadge } from './Badges';

export function ExportView({ model }) {
  const [copied, setCopied] = useState(false);
  const markdown = generateMarkdownReport(model);

  const downloadFile = (content, filename, mimeType) => {
    const blob = new Blob([content], { type: mimeType });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);
  };

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(markdown);
      setCopied(true);
      setTimeout(() => setCopied(false), 2500);
    } catch {
      setCopied(false);
    }
  };

  const slug = model.name.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');

  return (
    <div className="space-y-6">
      <div className="rounded-xl border border-slate-800 bg-slate-900/75 p-5 flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 className="font-display text-lg font-bold text-white">
            End-to-End Traceability &amp; Security Validation Report
          </h2>
          <p className="mt-1 text-xs text-slate-400">
            Full audit trail from engineering artifacts and Hungarian matches to STRIDE threats and simulation test outcomes.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <button
            type="button"
            onClick={handleCopy}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-950 px-3 py-2 text-xs font-semibold text-slate-200 hover:bg-slate-800 cursor-pointer"
          >
            {copied ? <Check className="h-4 w-4 text-emerald-400" /> : <Copy className="h-4 w-4" />}
            {copied ? 'Copied Markdown' : 'Copy Markdown'}
          </button>

          <button
            type="button"
            onClick={() => downloadFile(markdown, `${slug}-validation-report.md`, 'text/markdown')}
            className="inline-flex items-center gap-1.5 rounded-lg border border-cyan-500/40 bg-cyan-500/15 px-3 py-2 text-xs font-semibold text-cyan-200 hover:bg-cyan-500/25 cursor-pointer"
          >
            <Download className="h-4 w-4" />
            Download .md
          </button>

          <button
            type="button"
            onClick={() =>
              downloadFile(JSON.stringify(model, null, 2), `${slug}-validation-report.json`, 'application/json')
            }
            className="inline-flex items-center gap-1.5 rounded-lg bg-cyan-500 px-3 py-2 text-xs font-semibold text-slate-950 hover:bg-cyan-400 cursor-pointer"
          >
            <FileCode2 className="h-4 w-4" />
            Download .json
          </button>
        </div>
      </div>

      {/* Traceability Matrix Table */}
      <div className="rounded-xl border border-slate-800 bg-slate-900/75 overflow-hidden">
        <div className="border-b border-slate-800 px-5 py-3 bg-slate-950/70 font-display text-sm font-semibold text-white">
          Engineering Traceability Matrix
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-800 bg-slate-950/50 font-mono text-[11px] uppercase text-slate-400">
              <tr>
                <th className="px-4 py-3">Component</th>
                <th className="px-4 py-3">Firmware Function</th>
                <th className="px-4 py-3">Match</th>
                <th className="px-4 py-3">STRIDE Threat</th>
                <th className="px-4 py-3">Severity</th>
                <th className="px-4 py-3">Test Case</th>
                <th className="px-4 py-3">Validation</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-800/80">
              {model.threats.map((t) => {
                const match = model.hungarianMatches.find((m) => m.componentId === t.componentId);
                const tc = model.testCases.find((c) => c.threatId === t.id);
                return (
                  <tr key={t.id} className="hover:bg-slate-800/40">
                    <td className="px-4 py-3 font-medium text-white">{t.componentName}</td>
                    <td className="px-4 py-3 font-mono text-emerald-300">{t.functionName}</td>
                    <td className="px-4 py-3 font-mono text-cyan-300">
                      {match ? `${Math.round(match.confidence * 100)}%` : '—'}
                    </td>
                    <td className="px-4 py-3 text-slate-200">
                      <span className="font-mono text-cyan-400 mr-1.5">{t.id}</span>
                      {t.title}
                    </td>
                    <td className="px-4 py-3">
                      <SeverityBadge severity={t.severity} />
                    </td>
                    <td className="px-4 py-3 font-mono text-slate-300">{tc ? tc.id : '—'}</td>
                    <td className="px-4 py-3">
                      <TestResultBadge status={tc ? tc.lastRunStatus : 'Not Run'} />
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>

      {/* Markdown Preview */}
      <div className="rounded-xl border border-slate-800 bg-slate-950 p-5 overflow-x-auto">
        <pre className="font-mono text-xs leading-relaxed text-slate-300 whitespace-pre-wrap">
          {markdown}
        </pre>
      </div>
    </div>
  );
}
