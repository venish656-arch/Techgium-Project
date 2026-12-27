import React, { useState } from 'react';
import { Download, Copy, Check, FileCode2, FileText, X, ShieldCheck, Printer } from 'lucide-react';
import { generateMarkdownReport, calculateModelMetrics } from '../utils/analyzer';
import { SeverityBadge, StatusBadge, TestResultBadge } from './Badges';
import { AnimatedNumber } from './AnimatedNumber';

function escapeHtml(str) {
  return String(str ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function generateHtmlReport(model, metrics) {
  const rows = model.threats
    .map((t) => {
      const tc = model.testCases.find((c) => c.threatId === t.id);
      const sevClass =
        t.severity === 'Critical' || t.severity === 'High' ? 'badge-red' : 'badge-amber';
      const valStatus = tc ? tc.lastRunStatus : 'Not Run';
      const valClass =
        valStatus === 'Passed' ? 'badge-teal' : valStatus === 'Vulnerable' ? 'badge-red' : 'badge-slate';
      return `<tr>
        <td><strong>${escapeHtml(t.componentName)}</strong></td>
        <td class="mono teal">${escapeHtml(t.functionName)}</td>
        <td>${escapeHtml(t.id)}: ${escapeHtml(t.title)}</td>
        <td><span class="badge ${sevClass}">${escapeHtml(t.severity)}</span></td>
        <td><span class="badge ${valClass}">${escapeHtml(valStatus)}</span></td>
      </tr>`;
    })
    .join('');

  const threatCards = model.threats
    .map(
      (t) => `<div class="threat-card">
        <div class="threat-head">
          <strong>${escapeHtml(t.id)}: ${escapeHtml(t.title)}</strong>
          <span class="mono muted">${escapeHtml(t.severity)} · ${escapeHtml(t.status)} · ${escapeHtml(t.cwe)}</span>
        </div>
        <p>${escapeHtml(t.description)}</p>
        <div class="mitigation"><strong>Mitigation (${escapeHtml(t.controlCode)}):</strong> ${escapeHtml(t.mitigation)}</div>
      </div>`
    )
    .join('');

  return `<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <title>${escapeHtml(model.name)} — ThreatForge AI Report</title>
  <link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;600&family=Merriweather:wght@400;700&display=swap" rel="stylesheet" />
  <style>
    body { font-family: "Merriweather", Georgia, serif; background: #f8fafc; color: #0f172a; margin: 0; padding: 32px; }
    .sheet { max-width: 960px; margin: 0 auto; background: #fff; border: 1px solid #e2e8f0; border-radius: 12px; padding: 36px; }
    .eyebrow { font-family: "JetBrains Mono", monospace; font-size: 11px; font-weight: 600; color: #2563eb; text-transform: uppercase; letter-spacing: 0.06em; }
    h1 { font-size: 24px; margin: 6px 0 18px; }
    h2 { font-size: 16px; margin: 28px 0 12px; }
    .kpis { display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; padding-bottom: 20px; border-bottom: 1px solid #e2e8f0; }
    .kpi { background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 8px; padding: 12px; font-size: 12px; }
    .kpi-label { font-family: "JetBrains Mono", monospace; font-size: 10px; color: #64748b; text-transform: uppercase; }
    .kpi-val { font-weight: 700; margin-top: 4px; }
    table { width: 100%; border-collapse: collapse; font-size: 12px; border: 1px solid #e2e8f0; }
    th { font-family: "JetBrains Mono", monospace; font-size: 10px; text-transform: uppercase; color: #64748b; background: #f8fafc; text-align: left; padding: 10px 12px; border-bottom: 1px solid #e2e8f0; }
    td { padding: 10px 12px; border-bottom: 1px solid #e2e8f0; }
    .mono { font-family: "JetBrains Mono", monospace; }
    .teal { color: #0f766e; }
    .muted { color: #64748b; font-size: 11px; }
    .badge { font-family: "JetBrains Mono", monospace; font-size: 11px; font-weight: 600; padding: 2px 8px; border-radius: 4px; border: 1px solid; }
    .badge-red { background: #fff1f2; color: #be123c; border-color: #fecdd3; }
    .badge-amber { background: #fffbeb; color: #b45309; border-color: #fde68a; }
    .badge-teal { background: #f0fdfa; color: #0f766e; border-color: #99f6e4; }
    .badge-slate { background: #f1f5f9; color: #334155; border-color: #cbd5e1; }
    .threat-card { border: 1px solid #e2e8f0; background: #f8fafc; border-radius: 8px; padding: 14px; margin-bottom: 12px; font-size: 12px; }
    .threat-head { display: flex; justify-content: space-between; gap: 12px; margin-bottom: 6px; }
    .mitigation { background: #f0fdfa; border: 1px solid #99f6e4; color: #134e4a; padding: 8px 12px; border-radius: 6px; margin-top: 8px; }
    @media print { body { background: #fff; padding: 0; } .sheet { border: none; } }
  </style>
</head>
<body>
  <div class="sheet">
    <div class="eyebrow">ThreatForge AI · Audit-Ready Security Report</div>
    <h1>${escapeHtml(model.name)} — Threat &amp; Validation Report</h1>
    <div class="kpis">
      <div class="kpi"><div class="kpi-label">Target MCU</div><div class="kpi-val">${escapeHtml(model.targetMcu)}</div></div>
      <div class="kpi"><div class="kpi-label">Risk Score</div><div class="kpi-val" style="color:#be123c">${metrics.riskScore}/100 (${escapeHtml(metrics.riskGrade)})</div></div>
      <div class="kpi"><div class="kpi-label">Hungarian Match</div><div class="kpi-val" style="color:#0f766e">${metrics.matchRate}% · ${metrics.passedTests}/${metrics.totalTests} Passed</div></div>
    </div>
    <h2>1. Traceability Matrix (Artifact → Firmware → Threat → Validation)</h2>
    <table>
      <thead><tr><th>Component</th><th>Function</th><th>Threat</th><th>Severity</th><th>Validation</th></tr></thead>
      <tbody>${rows}</tbody>
    </table>
    <h2>2. STRIDE Threats &amp; Recommended Mitigations</h2>
    ${threatCards}
  </div>
</body>
</html>`;
}

export function ExportView({ model }) {
  const [copied, setCopied] = useState(false);
  const [previewFormat, setPreviewFormat] = useState(null); // null | 'md' | 'json'

  const markdown = generateMarkdownReport(model);
  const jsonString = JSON.stringify(model, null, 2);
  const metrics = calculateModelMetrics(model);
  const htmlReport = generateHtmlReport(model, metrics);
  const slug = model.name.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');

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

  const handleCopy = async (textToCopy = markdown) => {
    try {
      await navigator.clipboard.writeText(textToCopy);
      setCopied(true);
      setTimeout(() => setCopied(false), 2500);
    } catch {
      setCopied(false);
    }
  };

  const activePreviewContent =
    previewFormat === 'json' ? jsonString : previewFormat === 'html' ? htmlReport : markdown;
  const activeFilename =
    previewFormat === 'json'
      ? `${slug}-validation-report.json`
      : previewFormat === 'html'
        ? `${slug}-validation-report.html`
        : `${slug}-validation-report.md`;
  const activeMime =
    previewFormat === 'json'
      ? 'application/json'
      : previewFormat === 'html'
        ? 'text/html'
        : 'text/markdown';
  const activeSizeKb = (new Blob([activePreviewContent]).size / 1024).toFixed(1);

  return (
    <div className="space-y-6">
      <div className="editorial-card rounded-xl overflow-hidden grid grid-cols-1 lg:grid-cols-12">
        <div className="lg:col-span-9 p-6 flex flex-wrap items-center justify-between gap-4">
          <div>
            <h2 className="font-display text-xl font-bold text-slate-900">
              End-to-End Traceability &amp; Security Validation Report
            </h2>
            <p className="mt-1 text-xs sm:text-sm text-slate-600">
              Full audit trail covering <AnimatedNumber value={model.threats.length} /> STRIDE threats from engineering artifacts and Hungarian matches to simulation outcomes.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2.5">
            <button
              type="button"
              onClick={() => handleCopy(markdown)}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3.5 py-2 font-mono text-xs font-semibold text-slate-700 hover:bg-slate-50 cursor-pointer"
            >
              {copied ? <Check className="h-4 w-4 text-teal-600" /> : <Copy className="h-4 w-4" />}
              {copied ? 'Copied Markdown' : 'Copy Markdown'}
            </button>

            <button
              type="button"
              onClick={() => setPreviewFormat('html')}
              className="inline-flex items-center gap-1.5 rounded-lg border border-blue-200 bg-blue-50 px-3.5 py-2 font-mono text-xs font-semibold text-blue-700 hover:bg-blue-100 cursor-pointer"
            >
              <Download className="h-4 w-4" />
              Download Report (.html)
            </button>

            <button
              type="button"
              onClick={() => setPreviewFormat('md')}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3.5 py-2 font-mono text-xs font-semibold text-slate-700 hover:bg-slate-50 cursor-pointer"
            >
              <FileText className="h-4 w-4" />
              .md
            </button>

            <button
              type="button"
              onClick={() => setPreviewFormat('json')}
              className="inline-flex items-center gap-1.5 rounded-lg bg-blue-600 px-3.5 py-2 font-mono text-xs font-semibold text-white hover:bg-blue-700 cursor-pointer"
            >
              <FileCode2 className="h-4 w-4" />
              .json
            </button>
          </div>
        </div>

        <div className="lg:col-span-3 border-t lg:border-t-0 lg:border-l border-slate-200 bg-slate-50">
          <img
            src="/images/ecu-hardware.jpg"
            alt="Verified ECU Target Hardware"
            className="h-36 lg:h-full w-full object-cover"
          />
        </div>
      </div>

      {/* Traceability Matrix Table */}
      <div className="editorial-card rounded-xl overflow-hidden">
        <div className="border-b border-slate-200 px-5 py-3.5 bg-slate-50/80 font-display text-sm font-bold text-slate-900">
          Engineering Traceability Matrix
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-200 bg-slate-50 font-mono text-[11px] uppercase text-slate-500">
              <tr>
                <th className="px-4 py-3.5">Component</th>
                <th className="px-4 py-3.5">Firmware Function</th>
                <th className="px-4 py-3.5">Match</th>
                <th className="px-4 py-3.5">STRIDE Threat</th>
                <th className="px-4 py-3.5">Severity</th>
                <th className="px-4 py-3.5">Test Case</th>
                <th className="px-4 py-3.5">Validation</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200 bg-white">
              {model.threats.map((t) => {
                const match = model.hungarianMatches.find((m) => m.componentId === t.componentId);
                const tc = model.testCases.find((c) => c.threatId === t.id);
                return (
                  <tr key={t.id} className="hover:bg-blue-50/30">
                    <td className="px-4 py-3.5 font-bold text-slate-900">{t.componentName}</td>
                    <td className="px-4 py-3.5 font-mono font-semibold text-teal-700">{t.functionName}</td>
                    <td className="px-4 py-3.5 font-mono font-bold text-blue-700">
                      {match ? `${Math.round(match.confidence * 100)}%` : '—'}
                    </td>
                    <td className="px-4 py-3.5 text-slate-700">
                      <span className="font-mono font-bold text-blue-700 mr-1.5">{t.id}</span>
                      {t.title}
                    </td>
                    <td className="px-4 py-3.5">
                      <SeverityBadge severity={t.severity} />
                    </td>
                    <td className="px-4 py-3.5 font-mono text-slate-700">{tc ? tc.id : '—'}</td>
                    <td className="px-4 py-3.5">
                      <TestResultBadge status={tc ? tc.lastRunStatus : 'Not Run'} />
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>

      {/* Clean Rendered Download Preview Modal */}
      {previewFormat && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center p-4 sm:p-6 bg-slate-900/60 backdrop-blur-xs"
          role="dialog"
          aria-modal="true"
          aria-labelledby="download-preview-title"
        >
          <div className="w-[95vw] max-w-5xl max-h-[90vh] flex flex-col rounded-2xl border border-slate-200 bg-white shadow-2xl overflow-hidden">
            {/* Modal Header */}
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 bg-slate-50 px-6 py-4">
              <div className="flex items-center gap-3 min-w-0">
                <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-blue-600 text-white shrink-0">
                  {previewFormat === 'json' ? (
                    <FileCode2 className="h-4 w-4" />
                  ) : (
                    <FileText className="h-4 w-4" />
                  )}
                </div>
                <div className="min-w-0">
                  <h3 id="download-preview-title" className="font-display text-base font-bold text-slate-900 truncate">
                    Report Preview — {activeFilename}
                  </h3>
                  <div className="font-mono text-[11px] text-slate-500">
                    Size: {activeSizeKb} KB · Format: {previewFormat === 'json' ? 'Structured JSON' : 'Formatted Document (.md)'}
                  </div>
                </div>
              </div>

              <div className="flex items-center gap-2">
                <div className="inline-flex rounded-lg border border-slate-200 bg-white p-1">
                  <button
                    type="button"
                    onClick={() => setPreviewFormat('html')}
                    className={`rounded-md px-3 py-1 font-mono text-xs font-semibold cursor-pointer transition-colors ${
                      previewFormat === 'html'
                        ? 'bg-blue-50 text-blue-700 border border-blue-200'
                        : 'text-slate-600 hover:text-slate-900'
                    }`}
                  >
                    Report (.html)
                  </button>
                  <button
                    type="button"
                    onClick={() => setPreviewFormat('md')}
                    className={`rounded-md px-3 py-1 font-mono text-xs font-semibold cursor-pointer transition-colors ${
                      previewFormat === 'md'
                        ? 'bg-blue-50 text-blue-700 border border-blue-200'
                        : 'text-slate-600 hover:text-slate-900'
                    }`}
                  >
                    Markdown (.md)
                  </button>
                  <button
                    type="button"
                    onClick={() => setPreviewFormat('json')}
                    className={`rounded-md px-3 py-1 font-mono text-xs font-semibold cursor-pointer transition-colors ${
                      previewFormat === 'json'
                        ? 'bg-blue-50 text-blue-700 border border-blue-200'
                        : 'text-slate-600 hover:text-slate-900'
                    }`}
                  >
                    JSON (.json)
                  </button>
                </div>

                <button
                  type="button"
                  onClick={() => setPreviewFormat(null)}
                  className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-200/70 hover:text-slate-900 cursor-pointer"
                  aria-label="Close preview"
                >
                  <X className="h-5 w-5" />
                </button>
              </div>
            </div>

            {/* Formatted Document Preview (No raw markdown characters) */}
            <div className="flex-1 overflow-y-auto bg-slate-100 p-6 sm:p-8">
              {previewFormat !== 'json' ? (
                <div className="mx-auto max-w-4xl rounded-xl border border-slate-200 bg-white p-8 shadow-sm space-y-6">
                  <div className="border-b border-slate-200 pb-5">
                    <div className="font-mono text-xs font-semibold uppercase tracking-wider text-blue-600">
                      ThreatForge AI · Audit-Ready Security Report
                    </div>
                    <h1 className="mt-1 font-display text-2xl font-bold text-slate-900">
                      {model.name} — Threat &amp; Validation Report
                    </h1>
                    <div className="mt-4 grid grid-cols-2 sm:grid-cols-3 gap-3 text-xs">
                      <div className="rounded-lg bg-slate-50 border border-slate-200 p-3">
                        <div className="font-mono text-[10px] uppercase text-slate-500">Target MCU</div>
                        <div className="mt-0.5 font-semibold text-slate-900">{model.targetMcu}</div>
                      </div>
                      <div className="rounded-lg bg-slate-50 border border-slate-200 p-3">
                        <div className="font-mono text-[10px] uppercase text-slate-500">Risk Score</div>
                        <div className="mt-0.5 font-semibold text-rose-700">
                          {metrics.riskScore}/100 ({metrics.riskGrade})
                        </div>
                      </div>
                      <div className="rounded-lg bg-slate-50 border border-slate-200 p-3">
                        <div className="font-mono text-[10px] uppercase text-slate-500">Hungarian Match</div>
                        <div className="mt-0.5 font-semibold text-teal-700">
                          {metrics.matchRate}% · {metrics.passedTests}/{metrics.totalTests} Passed
                        </div>
                      </div>
                    </div>
                  </div>

                  <div>
                    <h2 className="font-display text-base font-bold text-slate-900 mb-3">
                      1. Traceability Matrix (Artifact → Firmware → Threat → Validation)
                    </h2>
                    <div className="overflow-x-auto rounded-lg border border-slate-200">
                      <table className="w-full text-left text-xs">
                        <thead className="bg-slate-50 border-b border-slate-200 font-mono text-[10px] uppercase text-slate-500">
                          <tr>
                            <th className="px-3 py-2.5">Component</th>
                            <th className="px-3 py-2.5">Function</th>
                            <th className="px-3 py-2.5">Threat</th>
                            <th className="px-3 py-2.5">Severity</th>
                            <th className="px-3 py-2.5">Validation</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-slate-200">
                          {model.threats.map((t) => {
                            const tc = model.testCases.find((c) => c.threatId === t.id);
                            return (
                              <tr key={t.id}>
                                <td className="px-3 py-2.5 font-semibold text-slate-900">{t.componentName}</td>
                                <td className="px-3 py-2.5 font-mono text-teal-700">{t.functionName}</td>
                                <td className="px-3 py-2.5 text-slate-700">{t.id}: {t.title}</td>
                                <td className="px-3 py-2.5"><SeverityBadge severity={t.severity} /></td>
                                <td className="px-3 py-2.5"><TestResultBadge status={tc ? tc.lastRunStatus : 'Not Run'} /></td>
                              </tr>
                            );
                          })}
                        </tbody>
                      </table>
                    </div>
                  </div>

                  <div>
                    <h2 className="font-display text-base font-bold text-slate-900 mb-3">
                      2. STRIDE Threats &amp; Recommended Mitigations
                    </h2>
                    <div className="space-y-3">
                      {model.threats.map((t) => (
                        <div key={t.id} className="rounded-lg border border-slate-200 bg-slate-50/70 p-4 space-y-2">
                          <div className="flex flex-wrap items-center justify-between gap-2">
                            <span className="font-display text-sm font-bold text-slate-900">
                              {t.id}: {t.title}
                            </span>
                            <div className="flex items-center gap-2">
                              <SeverityBadge severity={t.severity} />
                              <StatusBadge status={t.status} />
                            </div>
                          </div>
                          <p className="text-xs text-slate-600 leading-relaxed">{t.description}</p>
                          <div className="flex items-start gap-2 rounded bg-teal-50 border border-teal-200 px-3 py-2 text-xs text-teal-900">
                            <ShieldCheck className="h-4 w-4 text-teal-700 shrink-0 mt-0.5" />
                            <span>
                              <strong>Mitigation ({t.controlCode}):</strong> {t.mitigation}
                            </span>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              ) : (
                <div className="mx-auto max-w-4xl rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
                  <div className="mb-3 flex items-center justify-between border-b border-slate-200 pb-2 font-mono text-xs text-slate-500">
                    <span>JSON Payload Structure ({model.components.length} components, {model.threats.length} threats)</span>
                    <span className="text-blue-700 font-semibold">application/json</span>
                  </div>
                  <pre className="font-mono text-xs leading-relaxed text-slate-800 whitespace-pre-wrap overflow-x-auto">
                    {jsonString}
                  </pre>
                </div>
              )}
            </div>

            {/* Modal Footer */}
            <div className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-200 bg-slate-50 px-6 py-4">
              <span className="font-mono text-xs text-slate-500">
                Ready for ISO/SAE 21434 &amp; security audit archival
              </span>
              <div className="flex items-center gap-2.5">
                <button
                  type="button"
                  onClick={() => handleCopy(activePreviewContent)}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-4 py-2 font-mono text-xs font-semibold text-slate-700 hover:bg-slate-50 cursor-pointer"
                >
                  {copied ? <Check className="h-4 w-4 text-teal-600" /> : <Copy className="h-4 w-4" />}
                  {copied ? 'Copied!' : 'Copy Content'}
                </button>
                <button
                  type="button"
                  onClick={() => window.print()}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-4 py-2 font-mono text-xs font-semibold text-slate-700 hover:bg-slate-50 cursor-pointer"
                >
                  <Printer className="h-4 w-4" />
                  Print / PDF
                </button>
                <button
                  type="button"
                  onClick={() => setPreviewFormat(null)}
                  className="rounded-lg border border-slate-300 bg-white px-4 py-2 font-mono text-xs font-semibold text-slate-700 hover:bg-slate-50 cursor-pointer"
                >
                  Close
                </button>
                <button
                  type="button"
                  onClick={() => {
                    downloadFile(activePreviewContent, activeFilename, activeMime);
                  }}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-blue-600 px-5 py-2 font-mono text-xs font-semibold text-white shadow-sm hover:bg-blue-700 cursor-pointer transition-colors"
                >
                  <Download className="h-4 w-4" />
                  Confirm &amp; Download
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
