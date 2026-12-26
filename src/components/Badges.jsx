import React from 'react';

const SEVERITY_STYLES = {
  Critical: 'bg-rose-500/15 text-rose-300 border-rose-500/40',
  High: 'bg-amber-500/15 text-amber-300 border-amber-500/40',
  Medium: 'bg-yellow-500/15 text-yellow-200 border-yellow-500/35',
  Low: 'bg-sky-500/15 text-sky-300 border-sky-500/35',
};

const STATUS_STYLES = {
  Open: 'bg-rose-500/10 text-rose-300 border-rose-500/30',
  'In Progress': 'bg-cyan-500/10 text-cyan-300 border-cyan-500/30',
  Mitigated: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/35',
};

const ZONE_STYLES = {
  Untrusted: 'bg-rose-500/10 text-rose-300 border-rose-500/30',
  DMZ: 'bg-amber-500/10 text-amber-300 border-amber-500/30',
  'Internal Mesh': 'bg-cyan-500/10 text-cyan-300 border-cyan-500/30',
  'Privileged Mesh': 'bg-violet-500/15 text-violet-300 border-violet-500/30',
  'Restricted Data Tier': 'bg-emerald-500/10 text-emerald-300 border-emerald-500/30',
};

const TEST_RESULT_STYLES = {
  Passed: 'bg-emerald-500/15 text-emerald-300 border-emerald-500/40',
  Vulnerable: 'bg-rose-500/15 text-rose-300 border-rose-500/40',
  'Running...': 'bg-cyan-500/15 text-cyan-300 border-cyan-500/40',
  'Not Run': 'bg-slate-800 text-slate-300 border-slate-700',
};

export function SeverityBadge({ severity }) {
  const cls = SEVERITY_STYLES[severity] || 'bg-slate-800 text-slate-300 border-slate-700';
  return (
    <span className={`inline-flex items-center rounded-md border px-2 py-0.5 font-mono text-xs font-medium ${cls}`}>
      {severity}
    </span>
  );
}

export function StatusBadge({ status }) {
  const cls = STATUS_STYLES[status] || 'bg-slate-800 text-slate-300 border-slate-700';
  return (
    <span className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-medium ${cls}`}>
      <span
        className={`h-1.5 w-1.5 rounded-full ${
          status === 'Mitigated'
            ? 'bg-emerald-400'
            : status === 'In Progress'
              ? 'bg-cyan-400'
              : 'bg-rose-400'
        }`}
      />
      {status}
    </span>
  );
}

export function StrideBadge({ stride }) {
  return (
    <span className="inline-flex items-center rounded-md border border-slate-700 bg-slate-800/80 px-2 py-0.5 font-mono text-xs text-slate-200">
      {stride}
    </span>
  );
}

export function ZoneBadge({ zone }) {
  const cls = ZONE_STYLES[zone] || 'bg-slate-800 text-slate-300 border-slate-700';
  return (
    <span className={`inline-flex items-center rounded border px-2 py-0.5 font-mono text-[11px] font-medium ${cls}`}>
      {zone}
    </span>
  );
}

export function TestResultBadge({ status }) {
  const cls = TEST_RESULT_STYLES[status] || TEST_RESULT_STYLES['Not Run'];
  return (
    <span className={`inline-flex items-center rounded-md border px-2.5 py-0.5 font-mono text-xs font-medium ${cls}`}>
      {status}
    </span>
  );
}
