import React from 'react';
import {
  ShieldAlert,
  LayoutGrid,
  GitMerge,
  Network,
  FlaskConical,
  FileCheck2,
  Plus,
  X,
  Cpu,
} from 'lucide-react';

export const NAV_ITEMS = [
  { id: 'overview', label: 'Architecture & Pipeline', icon: LayoutGrid },
  { id: 'matching', label: 'Hungarian Matching', icon: GitMerge },
  { id: 'stride', label: 'STRIDE & Attack Trees', icon: Network },
  { id: 'validation', label: 'Security Validation', icon: FlaskConical },
  { id: 'export', label: 'Traceability & Report', icon: FileCheck2 },
];

export function Sidebar({
  models,
  activeModelId,
  onSelectModel,
  activeTab,
  onSelectTab,
  onOpenNewModal,
  threatCount,
  vulnerableTestCount,
  backendStatus,
  mobileOpen,
  onCloseMobile,
}) {
  const content = (
    <div className="flex h-full flex-col bg-slate-950 border-r border-slate-800/90">
      <div className="flex items-center justify-between px-4 py-4 border-b border-slate-800/80">
        <div className="flex items-center gap-2.5">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-cyan-500/15 border border-cyan-400/40 text-cyan-300">
            <ShieldAlert className="h-5 w-5" />
          </div>
          <div>
            <div className="font-display text-sm font-bold tracking-tight text-slate-100">
              ThreatForge
            </div>
            <div className="font-mono text-[10px] text-cyan-400/90">
              Embedded Threat &amp; Validation
            </div>
          </div>
        </div>
        {mobileOpen && (
          <button
            type="button"
            onClick={onCloseMobile}
            className="rounded-lg p-1.5 text-slate-400 hover:bg-slate-800 hover:text-slate-100 lg:hidden"
            aria-label="Close navigation"
          >
            <X className="h-5 w-5" />
          </button>
        )}
      </div>

      <div className="p-3 border-b border-slate-800/80">
        <div className="mb-2 flex items-center justify-between px-1">
          <span className="font-mono text-[11px] uppercase tracking-wider text-slate-400">
            Embedded Targets
          </span>
          <button
            type="button"
            onClick={() => {
              onOpenNewModal();
              onCloseMobile();
            }}
            className="inline-flex items-center gap-1 rounded-md border border-cyan-500/40 bg-cyan-500/10 px-2 py-1 text-xs font-medium text-cyan-300 hover:bg-cyan-500/20 transition-colors cursor-pointer"
          >
            <Plus className="h-3.5 w-3.5" />
            Ingest
          </button>
        </div>

        <div className="space-y-1 max-h-48 overflow-y-auto pr-0.5">
          {models.map((model) => {
            const active = model.id === activeModelId;
            return (
              <button
                key={model.id}
                type="button"
                onClick={() => {
                  onSelectModel(model.id);
                  onCloseMobile();
                }}
                className={`w-full flex items-start gap-2.5 rounded-lg px-2.5 py-2 text-left transition-colors cursor-pointer ${
                  active
                    ? 'bg-slate-800/90 text-slate-100 border border-slate-700'
                    : 'text-slate-400 hover:bg-slate-900 hover:text-slate-200 border border-transparent'
                }`}
              >
                <Cpu className={`mt-0.5 h-4 w-4 shrink-0 ${active ? 'text-cyan-400' : 'text-slate-500'}`} />
                <div className="min-w-0 flex-1">
                  <div className="truncate text-xs font-semibold">{model.name}</div>
                  <div className="truncate font-mono text-[10px] text-slate-500">
                    {model.targetMcu}
                  </div>
                </div>
              </button>
            );
          })}
        </div>
      </div>

      <nav className="flex-1 p-3 space-y-1" aria-label="Workspace Views">
        <div className="mb-2 px-1 font-mono text-[11px] uppercase tracking-wider text-slate-400">
          Analysis Pipeline
        </div>
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          const active = activeTab === item.id;
          return (
            <button
              key={item.id}
              type="button"
              onClick={() => {
                onSelectTab(item.id);
                onCloseMobile();
              }}
              className={`w-full flex items-center justify-between rounded-lg px-3 py-2 text-sm font-medium transition-colors cursor-pointer ${
                active
                  ? 'bg-cyan-500/12 text-cyan-300 border border-cyan-500/35'
                  : 'text-slate-300 hover:bg-slate-900 hover:text-white border border-transparent'
              }`}
            >
              <span className="flex items-center gap-2.5">
                <Icon className={`h-4 w-4 ${active ? 'text-cyan-400' : 'text-slate-400'}`} />
                {item.label}
              </span>
              {item.id === 'stride' && (
                <span className="rounded-full bg-slate-800 px-2 py-0.5 font-mono text-[11px] text-slate-300">
                  {threatCount}
                </span>
              )}
              {item.id === 'validation' && vulnerableTestCount > 0 && (
                <span className="rounded-full bg-rose-500/20 px-2 py-0.5 font-mono text-[11px] text-rose-300">
                  {vulnerableTestCount}
                </span>
              )}
            </button>
          );
        })}
      </nav>

      <div className="p-4 border-t border-slate-800/80 text-xs text-slate-400">
        <div className="rounded-lg border border-slate-800 bg-slate-900/70 p-3">
          <div className="flex items-center gap-2 font-mono text-[11px] font-semibold text-slate-200">
            <span
              className={`h-2 w-2 rounded-full ${
                backendStatus.connected ? 'bg-emerald-400' : 'bg-cyan-400'
              }`}
            />
            {backendStatus.mode}
          </div>
          <p className="mt-1 text-[11px] leading-relaxed text-slate-400">
            {backendStatus.connected
              ? 'Synced with Python FastAPI analysis engine.'
              : 'FastAPI client ready (VITE_API_BASE_URL). Running deterministic local simulation.'}
          </p>
        </div>
      </div>
    </div>
  );

  return (
    <>
      <aside className="hidden lg:block lg:w-72 lg:shrink-0">{content}</aside>

      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden" role="dialog" aria-modal="true">
          <div
            className="fixed inset-0 bg-slate-950/80 backdrop-blur-xs"
            onClick={onCloseMobile}
          />
          <div className="relative z-10 w-72 max-w-[85vw] h-full">{content}</div>
        </div>
      )}
    </>
  );
}
