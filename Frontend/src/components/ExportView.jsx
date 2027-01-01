import React, { useEffect, useState } from 'react';
import { Download, Copy, Check, FileCode2, FileText, X, ShieldCheck, Printer } from 'lucide-react';
import { generateMarkdownReport, calculateProjectMetrics } from '../utils/analyzer';
import { SeverityBadge, MatchStatusBadge, VerdictBadge } from './Badges';
import { AnimatedNumber } from './AnimatedNumber';

function escapeHtml(str) {
  return String(str ?? '')
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;');
}

function generateHtmlReport(project, metrics) {
  const components = project.architecture?.components || [];
  const interfaces = project.architecture?.interfaces || [];
  const functions = project.plan?.functions || [];
  const mappings = project.plan?.mappings || [];
  const threats = project.plan?.threats || [];
  const results = project.validation?.results || [];
  const untested = threats.filter((t) => !t.has_validation_case);

  const mapRows = mappings
    .map((m) => {
      const iface = interfaces.find((i) => i.id === m.interface_id);
      const fn = functions.find((f) => f.id === m.function_id);
      return `<tr>
        <td><strong>${escapeHtml(iface?.name || m.interface_id)}</strong></td>
        <td class="mono teal">${escapeHtml(fn ? `${fn.name}()` : '—')}</td>
        <td class="mono">${escapeHtml(fn ? `${fn.filename}:${fn.line_number}` : '—')}</td>
        <td class="mono">${Math.round((m.similarity || 0) * 100)}%</td>
        <td><span class="badge badge-slate">${escapeHtml(m.status)}</span></td>
      </tr>`;
    })
    .join('');

  const threatCards = threats
    .map(
      (t) => `<div class="card">
        <div class="row-head">
          <strong>${escapeHtml(t.id)}: ${escapeHtml(t.title)}</strong>
          <span class="mono muted">L:${t.likelihood} × I:${t.impact} = ${t.risk_score}/25 (${escapeHtml(t.severity)}) · ${t.has_validation_case ? 'Validation Case' : 'Review-Only'}</span>
        </div>
        <p>${escapeHtml(t.description)}</p>
        <div class="mitigation"><strong>Mitigation (${escapeHtml(t.control_code)}):</strong> ${escapeHtml(t.mitigation)}</div>
      </div>`
    )
    .join('');

  const valRows = results
    .map(
      (r) => `<tr>
        <td class="mono">${escapeHtml(r.case_id)}</td>
        <td class="mono">${escapeHtml(r.policy)}</td>
        <td class="mono">${escapeHtml(r.expected_outcome)}</td>
        <td class="mono">${escapeHtml(r.actual_outcome)}</td>
        <td><span class="badge ${r.verdict === 'PASS' ? 'badge-teal' : r.verdict === 'FAIL' ? 'badge-red' : 'badge-amber'}">${escapeHtml(r.verdict)}</span></td>
        <td>${escapeHtml(r.evidence)}</td>
      </tr>`
    )
    .join('');

  return `<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <title>${escapeHtml(project.name)} — ThreatForge AI Report</title>
  <style>
    body { font-family: Georgia, Cambria, "Times New Roman", serif; background: #f8fafc; color: #0f172a; margin: 0; padding: 32px; }
    .sheet { max-width: 980px; margin: 0 auto; background: #fff; border: 1px solid #e2e8f0; border-radius: 12px; padding: 36px; }
    .eyebrow { font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; font-size: 11px; font-weight: 700; color: #2563eb; text-transform: uppercase; letter-spacing: 0.06em; }
    h1 { font-size: 24px; margin: 6px 0 16px; }
    h2 { font-size: 16px; margin: 28px 0 12px; border-bottom: 1px solid #e2e8f0; padding-bottom: 6px; }
    .kpis { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; margin-bottom: 20px; }
    .kpi { background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 8px; padding: 12px; font-size: 12px; }
    .kpi-label { font-family: ui-monospace, monospace; font-size: 10px; color: #64748b; text-transform: uppercase; }
    .kpi-val { font-weight: 700; margin-top: 4px; font-size: 15px; }
    table { width: 100%; border-collapse: collapse; font-size: 12px; border: 1px solid #e2e8f0; margin-bottom: 16px; }
    th { font-family: ui-monospace, monospace; font-size: 10px; text-transform: uppercase; color: #64748b; background: #f8fafc; text-align: left; padding: 10px 12px; border-bottom: 1px solid #e2e8f0; }
    td { padding: 10px 12px; border-bottom: 1px solid #e2e8f0; }
    .mono { font-family: ui-monospace, monospace; }
    .teal { color: #0f766e; }
    .muted { color: #64748b; font-size: 11px; }
    .badge { font-family: ui-monospace, monospace; font-size: 11px; font-weight: 700; padding: 2px 8px; border-radius: 4px; border: 1px solid; }
    .badge-red { background: #fff1f2; color: #be123c; border-color: #fecdd3; }
    .badge-amber { background: #fffbeb; color: #b45309; border-color: #fde68a; }
    .badge-teal { background: #f0fdfa; color: #0f766e; border-color: #99f6e4; }
    .badge-slate { background: #f1f5f9; color: #334155; border-color: #cbd5e1; }
    .card { border: 1px solid #e2e8f0; background: #f8fafc; border-radius: 8px; padding: 14px; margin-bottom: 10px; font-size: 12px; }
    .row-head { display: flex; justify-content: space-between; gap: 12px; margin-bottom: 6px; }
    .mitigation { background: #f0fdfa; border: 1px solid #99f6e4; color: #134e4a; padding: 8px 12px; border-radius: 6px; margin-top: 8px; }
    @media print { body { background: #fff; padding: 0; } .sheet { border: none; } }
  </style>
</head>
<body>
  <div class="sheet">
    <div class="eyebrow">ThreatForge AI · Security Analysis &amp; Validation Report</div>
    <h1>${escapeHtml(project.name)}</h1>
    <div class="kpis">
      <div class="kpi"><div class="kpi-label">Stage / Revision</div><div class="kpi-val">${escapeHtml(project.stage)} (Rev ${project.revision})</div></div>
      <div class="kpi"><div class="kpi-label">Architecture</div><div class="kpi-val">${components.length} ECUs · ${interfaces.length} Interfaces</div></div>
      <div class="kpi"><div class="kpi-label">Max Risk (1–25)</div><div class="kpi-val" style="color:#be123c">${metrics.maxRiskScore}/25 (${escapeHtml(metrics.riskGrade)})</div></div>
      <div class="kpi"><div class="kpi-label">Validation</div><div class="kpi-val" style="color:#0f766e">${metrics.passCount} PASS · ${metrics.failCount} FAIL</div></div>
    </div>
    <h2>1. Function Mapping Results (${mappings.length})</h2>
    <table><thead><tr><th>Interface</th><th>Matched Function</th><th>Location</th><th>Similarity</th><th>Status</th></tr></thead><tbody>${mapRows}</tbody></table>
    <h2>2. STRIDE Review Findings &amp; Risk Distribution (1–25)</h2>
    <p class="mono muted">Critical (17–25): ${metrics.severityCounts.Critical} · High (10–16): ${metrics.severityCounts.High} · Medium (5–9): ${metrics.severityCounts.Medium} · Low (1–4): ${metrics.severityCounts.Low}</p>
    ${threatCards}
    <h2>3. Validation Results &amp; Evidence</h2>
    ${results.length ? `<table><thead><tr><th>Case ID</th><th>Policy</th><th>Expected</th><th>Actual</th><th>Verdict</th><th>Evidence</th></tr></thead><tbody>${valRows}</tbody></table>` : '<p class="muted">No validation run executed yet.</p>'}
    <h2>4. Untested Review-Only Items (${untested.length})</h2>
    ${untested.length ? untested.map((u) => `<div class="card"><strong>${escapeHtml(u.id)}: ${escapeHtml(u.title)}</strong> — UNTESTED (no validation case mapped)</div>`).join('') : '<p class="muted">All threats have validation cases.</p>'}
  </div>
</body>
</html>`;
}

export function ExportView({ project }) {
  const [copied, setCopied] = useState(false);
  const [previewFormat, setPreviewFormat] = useState(null); // null | 'html' | 'md' | 'json'

  useEffect(() => {
    if (!previewFormat) return;
    const onKeyDown = (e) => {
      if (e.key === 'Escape') setPreviewFormat(null);
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [previewFormat]);

  const metrics = calculateProjectMetrics(project);
  const markdown = generateMarkdownReport(project);
  const jsonString = JSON.stringify(project, null, 2);
  const htmlReport = generateHtmlReport(project, metrics);
  const slug = (project.name || 'threatforge-project')
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-|-$/g, '');

  const components = project.architecture?.components || [];
  const interfaces = project.architecture?.interfaces || [];
  const functions = project.plan?.functions || [];
  const mappings = project.plan?.mappings || [];
  const threats = project.plan?.threats || [];
  const results = project.validation?.results || [];
  const untested = threats.filter((t) => !t.has_validation_case);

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
      ? `${slug}-report.json`
      : previewFormat === 'html'
        ? `${slug}-report.html`
        : `${slug}-report.md`;
  const activeMime =
    previewFormat === 'json'
      ? 'application/json'
      : previewFormat === 'html'
        ? 'text/html'
        : 'text/markdown';
  const activeSizeKb = (new Blob([activePreviewContent]).size / 1024).toFixed(1);

  return (
    <div className="space-y-6">
      <div className="editorial-card rounded-xl p-6 flex flex-wrap items-center justify-between gap-4">
        <div>
          <div className="font-mono text-xs font-semibold uppercase tracking-wider text-blue-700">
            Step 10 · Final Report &amp; Traceability
          </div>
          <h2 className="mt-1 font-display text-xl font-bold text-slate-900">
            Project Summary, Mappings, STRIDE &amp; Validation Evidence
          </h2>
          <p className="mt-1 text-xs sm:text-sm text-slate-600">
            Covers <AnimatedNumber value={threats.length} /> STRIDE findings,{' '}
            <AnimatedNumber value={results.length} /> validation results, and{' '}
            <AnimatedNumber value={untested.length} /> untested review-only items.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <button
            type="button"
            onClick={() => handleCopy(markdown)}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3.5 py-2 font-mono text-xs font-semibold text-slate-700 hover:bg-slate-50 cursor-pointer"
          >
            {copied ? <Check className="h-4 w-4 text-teal-600" /> : <Copy className="h-4 w-4" />}
            {copied ? 'Copied' : 'Copy Markdown'}
          </button>

          <button
            type="button"
            onClick={() => setPreviewFormat('html')}
            className="inline-flex items-center gap-1.5 rounded-lg bg-blue-600 px-4 py-2 font-mono text-xs font-semibold text-white hover:bg-blue-700 cursor-pointer"
          >
            <Download className="h-4 w-4" />
            Preview &amp; Export Report / PDF
          </button>

          <button
            type="button"
            onClick={() => setPreviewFormat('md')}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-2 font-mono text-xs font-semibold text-slate-700 hover:bg-slate-50 cursor-pointer"
          >
            <FileText className="h-4 w-4" />
            .md
          </button>

          <button
            type="button"
            onClick={() => setPreviewFormat('json')}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3 py-2 font-mono text-xs font-semibold text-slate-700 hover:bg-slate-50 cursor-pointer"
          >
            <FileCode2 className="h-4 w-4" />
            .json
          </button>
        </div>
      </div>

      {/* Traceability Summary Table */}
      <div className="editorial-card rounded-xl overflow-hidden">
        <div className="border-b border-slate-200 px-5 py-3.5 bg-slate-50/80 font-display text-sm font-bold text-slate-900">
          End-to-End Traceability Matrix
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-200 bg-slate-50 font-mono text-[11px] uppercase text-slate-500">
              <tr>
                <th className="px-4 py-3">Interface</th>
                <th className="px-4 py-3">Matched Function</th>
                <th className="px-4 py-3">Mapping</th>
                <th className="px-4 py-3">STRIDE Threat</th>
                <th className="px-4 py-3">Risk (1–25)</th>
                <th className="px-4 py-3">Verdict</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200 bg-white">
              {threats.length === 0 ? (
                <tr>
                  <td colSpan={6} className="px-4 py-8 text-center text-slate-500">
                    Run Source Analysis to populate the traceability matrix.
                  </td>
                </tr>
              ) : (
                threats.map((t) => {
                  const iface = interfaces.find((i) => i.id === t.interface_id);
                  const map = mappings.find((m) => m.interface_id === t.interface_id);
                  const fn = t.function_id ? functions.find((f) => f.id === t.function_id) : null;
                  const res = results.find((r) => r.threat_id === t.id);

                  return (
                    <tr key={t.id} className="hover:bg-blue-50/30">
                      <td className="px-4 py-3.5 font-bold text-slate-900">
                        {iface?.name || t.interface_id}
                      </td>
                      <td className="px-4 py-3.5 font-mono text-teal-700 font-semibold">
                        {fn ? `${fn.name}()` : '—'}
                      </td>
                      <td className="px-4 py-3.5">
                        <MatchStatusBadge status={map?.status || 'UNMATCHED'} />
                      </td>
                      <td className="px-4 py-3.5 text-slate-700">
                        <span className="font-mono font-bold text-blue-700 mr-1.5">{t.id}</span>
                        {t.title}
                      </td>
                      <td className="px-4 py-3.5">
                        <div className="flex items-center gap-2">
                          <span className="font-mono font-bold text-slate-900">{t.risk_score}/25</span>
                          <SeverityBadge severity={t.severity} />
                        </div>
                      </td>
                      <td className="px-4 py-3.5">
                        <VerdictBadge verdict={res ? res.verdict : 'UNTESTED'} />
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      </div>

      {/* Download Preview Modal (Escape to close) */}
      {previewFormat && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center p-4 sm:p-6 bg-slate-900/60 backdrop-blur-xs"
          role="dialog"
          aria-modal="true"
          aria-labelledby="download-preview-title"
        >
          <div className="w-[95vw] max-w-5xl max-h-[90vh] flex flex-col rounded-2xl border border-slate-200 bg-white shadow-2xl overflow-hidden">
            <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 bg-slate-50 px-6 py-4">
              <div className="flex items-center gap-3 min-w-0">
                <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-blue-600 text-white shrink-0">
                  {previewFormat === 'json' ? <FileCode2 className="h-4 w-4" /> : <FileText className="h-4 w-4" />}
                </div>
                <div className="min-w-0">
                  <h3 id="download-preview-title" className="font-display text-base font-bold text-slate-900 truncate">
                    Report Preview — {activeFilename}
                  </h3>
                  <div className="font-mono text-[11px] text-slate-500">
                    Size: {activeSizeKb} KB · Press Esc to close
                  </div>
                </div>
              </div>

              <div className="flex items-center gap-2">
                <div className="inline-flex rounded-lg border border-slate-200 bg-white p-1">
                  {['html', 'md', 'json'].map((fmt) => (
                    <button
                      key={fmt}
                      type="button"
                      onClick={() => setPreviewFormat(fmt)}
                      className={`rounded-md px-3 py-1 font-mono text-xs font-semibold cursor-pointer uppercase ${
                        previewFormat === fmt
                          ? 'bg-blue-50 text-blue-700 border border-blue-200'
                          : 'text-slate-600 hover:text-slate-900'
                      }`}
                    >
                      {fmt}
                    </button>
                  ))}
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

            <div className="flex-1 overflow-y-auto bg-slate-100 p-6">
              {previewFormat !== 'json' ? (
                <div className="mx-auto max-w-4xl rounded-xl border border-slate-200 bg-white p-8 shadow-sm space-y-6">
                  <div className="border-b border-slate-200 pb-4">
                    <div className="font-mono text-xs font-semibold uppercase text-blue-600">
                      ThreatForge AI · Project &amp; Security Report
                    </div>
                    <h1 className="mt-1 font-display text-2xl font-bold text-slate-900">{project.name}</h1>
                    <div className="mt-4 grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
                      <div className="rounded-lg bg-slate-50 border border-slate-200 p-3">
                        <div className="font-mono text-[10px] uppercase text-slate-500">Stage</div>
                        <div className="mt-0.5 font-bold text-slate-900">{project.stage} (Rev {project.revision})</div>
                      </div>
                      <div className="rounded-lg bg-slate-50 border border-slate-200 p-3">
                        <div className="font-mono text-[10px] uppercase text-slate-500">Architecture</div>
                        <div className="mt-0.5 font-bold text-slate-900">{components.length} ECUs · {interfaces.length} Ifaces</div>
                      </div>
                      <div className="rounded-lg bg-slate-50 border border-slate-200 p-3">
                        <div className="font-mono text-[10px] uppercase text-slate-500">Max Risk (1–25)</div>
                        <div className="mt-0.5 font-bold text-rose-700">{metrics.maxRiskScore}/25 ({metrics.riskGrade})</div>
                      </div>
                      <div className="rounded-lg bg-slate-50 border border-slate-200 p-3">
                        <div className="font-mono text-[10px] uppercase text-slate-500">Validation</div>
                        <div className="mt-0.5 font-bold text-teal-700">{metrics.passCount} PASS · {metrics.failCount} FAIL</div>
                      </div>
                    </div>
                  </div>

                  <div>
                    <h2 className="font-display text-base font-bold text-slate-900 mb-2">
                      STRIDE Findings &amp; Mitigations ({threats.length})
                    </h2>
                    <div className="space-y-2.5">
                      {threats.map((t) => (
                        <div key={t.id} className="rounded-lg border border-slate-200 bg-slate-50 p-3.5 text-xs space-y-1.5">
                          <div className="flex flex-wrap items-center justify-between gap-2">
                            <span className="font-bold text-slate-900">{t.id}: {t.title}</span>
                            <span className="font-mono text-[11px] font-bold text-rose-700">
                              L:{t.likelihood} × I:{t.impact} = {t.risk_score}/25 ({t.severity})
                            </span>
                          </div>
                          <p className="text-slate-600">{t.description}</p>
                          <div className="flex items-start gap-2 rounded bg-teal-50 border border-teal-200 px-3 py-1.5 text-teal-900">
                            <ShieldCheck className="h-4 w-4 text-teal-700 shrink-0 mt-0.5" />
                            <span><strong>Mitigation:</strong> {t.mitigation}</span>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              ) : (
                <div className="mx-auto max-w-4xl rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
                  <pre className="font-mono text-xs leading-relaxed text-slate-800 whitespace-pre-wrap">
                    {jsonString}
                  </pre>
                </div>
              )}
            </div>

            <div className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-200 bg-slate-50 px-6 py-4">
              <span className="font-mono text-xs text-slate-500">
                Includes architecture, mappings, 1–25 risk scores, validation evidence &amp; untested items
              </span>
              <div className="flex items-center gap-2.5">
                <button
                  type="button"
                  onClick={() => window.print()}
                  className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-4 py-2 font-mono text-xs font-semibold text-slate-700 hover:bg-slate-50 cursor-pointer"
                >
                  <Printer className="h-4 w-4" />
                  Print / Save PDF
                </button>
                <button
                  type="button"
                  onClick={() => downloadFile(activePreviewContent, activeFilename, activeMime)}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-blue-600 px-5 py-2 font-mono text-xs font-semibold text-white hover:bg-blue-700 cursor-pointer"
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
