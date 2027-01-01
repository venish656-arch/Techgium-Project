import React from 'react';

const SEVERITY_STYLES = {
  Critical: 'bg-rose-50 text-rose-700 border-rose-200',
  High: 'bg-amber-50 text-amber-700 border-amber-200',
  Medium: 'bg-yellow-50 text-yellow-800 border-yellow-200',
  Low: 'bg-sky-50 text-sky-700 border-sky-200',
};

const STATUS_STYLES = {
  Open: 'bg-rose-50 text-rose-700 border-rose-200',
  'In Progress': 'bg-blue-50 text-blue-700 border-blue-200',
  Mitigated: 'bg-teal-50 text-teal-700 border-teal-200',
};

const ZONE_STYLES = {
  Untrusted: 'bg-rose-50 text-rose-700 border-rose-200',
  DMZ: 'bg-amber-50 text-amber-700 border-amber-200',
  'Internal Mesh': 'bg-blue-50 text-blue-700 border-blue-200',
  'Privileged Mesh': 'bg-indigo-50 text-indigo-700 border-indigo-200',
  'Restricted Data Tier': 'bg-teal-50 text-teal-700 border-teal-200',
};

const MATCH_STATUS_STYLES = {
  MATCHED: 'bg-teal-50 text-teal-700 border-teal-200',
  REVIEW: 'bg-amber-50 text-amber-700 border-amber-200',
  UNMATCHED: 'bg-rose-50 text-rose-700 border-rose-200',
};

const VERDICT_STYLES = {
  PASS: 'bg-teal-50 text-teal-700 border-teal-200',
  FAIL: 'bg-rose-50 text-rose-700 border-rose-200',
  ERROR: 'bg-amber-50 text-amber-800 border-amber-200',
  UNTESTED: 'bg-slate-100 text-slate-700 border-slate-200',
};

export function SeverityBadge({ severity }) {
  const cls = SEVERITY_STYLES[severity] || 'bg-slate-100 text-slate-700 border-slate-200';
  return (
    <span className={`inline-flex items-center rounded border px-2 py-0.5 font-mono text-xs font-semibold ${cls}`}>
      {severity}
    </span>
  );
}

export function StatusBadge({ status }) {
  const cls = STATUS_STYLES[status] || 'bg-slate-100 text-slate-700 border-slate-200';
  return (
    <span className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 font-mono text-[11px] font-semibold ${cls}`}>
      <span
        className={`h-1.5 w-1.5 rounded-full ${
          status === 'Mitigated'
            ? 'bg-teal-600'
            : status === 'In Progress'
              ? 'bg-blue-600'
              : 'bg-rose-600'
        }`}
      />
      {status}
    </span>
  );
}

export function StrideBadge({ stride }) {
  return (
    <span className="inline-flex items-center rounded border border-slate-200 bg-slate-100 px-2 py-0.5 font-mono text-xs font-medium text-slate-700">
      {stride}
    </span>
  );
}

export function ZoneBadge({ zone }) {
  const cls = ZONE_STYLES[zone] || 'bg-slate-100 text-slate-700 border-slate-200';
  return (
    <span className={`inline-flex items-center rounded border px-2 py-0.5 font-mono text-[11px] font-semibold ${cls}`}>
      {zone}
    </span>
  );
}

export function MatchStatusBadge({ status }) {
  const cls = MATCH_STATUS_STYLES[status] || MATCH_STATUS_STYLES.UNMATCHED;
  return (
    <span className={`inline-flex items-center rounded border px-2.5 py-0.5 font-mono text-xs font-semibold ${cls}`}>
      {status}
    </span>
  );
}

export function VerdictBadge({ verdict }) {
  const cls = VERDICT_STYLES[verdict] || VERDICT_STYLES.UNTESTED;
  return (
    <span className={`inline-flex items-center rounded border px-2.5 py-0.5 font-mono text-xs font-semibold ${cls}`}>
      {verdict}
    </span>
  );
}
