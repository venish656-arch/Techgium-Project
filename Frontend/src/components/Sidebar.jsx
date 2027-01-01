import React, { useEffect } from 'react';
import { Link } from 'react-router-dom';
import {
  ShieldAlert,
  LayoutGrid,
  Edit3,
  GitMerge,
  Network,
  FlaskConical,
  FileCheck2,
  Plus,
  X,
  Cpu,
  Lock,
} from 'lucide-react';

export const NAV_ITEMS = [
  { id: 'overview', label: 'Architecture Graph', icon: LayoutGrid, requiresPlan: false },
  { id: 'review', label: 'Review & Edit Arch', icon: Edit3, requiresPlan: false },
  { id: 'matching', label: 'Hungarian Matching', icon: GitMerge, requiresPlan: true },
  { id: 'stride', label: 'STRIDE & Risk (1–25)', icon: Network, requiresPlan: true },
  { id: 'validation', label: 'Security Validation', icon: FlaskConical, requiresPlan: true },
  { id: 'export', label: 'Report & Export', icon: FileCheck2, requiresPlan: false },
];

export function Sidebar({
  projects,
  activeProject,
  onSelectProject,
  activeTab,
  onSelectTab,
  onOpenNewProject,
  threatCount,
  failCount,
  mobileOpen,
  onCloseMobile,
}) {
  useEffect(() => {
    if (!mobileOpen) return;
    const onKeyDown = (e) => {
      if (e.key === 'Escape') onCloseMobile();
    };
    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [mobileOpen, onCloseMobile]);

  const hasPlan = Boolean(activeProject?.plan);

  const content = (
    <div className="flex h-full flex-col bg-white border-r border-slate-200">
      <div className="h-[76px] flex items-center justify-between px-4 border-b border-slate-200">
        <Link to="/" className="flex items-center gap-2.5 group">
          <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-blue-600 text-white shadow-xs group-hover:bg-blue-700 transition-colors">
            <ShieldAlert className="h-5 w-5" />
          </div>
          <div>
            <div className="font-display text-sm font-bold tracking-tight text-slate-900">
              ThreatForge AI
            </div>
            <div className="font-mono text-[10px] font-semibold text-blue-600">
              Embedded Threat &amp; Validation
            </div>
          </div>
        </Link>
        {mobileOpen && (
          <button
            type="button"
            onClick={onCloseMobile}
            className="rounded-lg p-1.5 text-slate-500 hover:bg-slate-100 hover:text-slate-900 lg:hidden"
            aria-label="Close navigation"
          >
            <X className="h-5 w-5" />
          </button>
        )}
      </div>

      <div className="p-3.5 border-b border-slate-200">
        <div className="mb-2.5 flex items-center justify-between px-1">
          <span className="font-mono text-[11px] font-semibold uppercase tracking-wider text-slate-500">
            Projects ({projects.length})
          </span>
          <button
            type="button"
            onClick={() => {
              onOpenNewProject();
              onCloseMobile();
            }}
            className="inline-flex items-center gap-1 rounded-md border border-blue-200 bg-blue-50 px-2 py-1 font-mono text-[11px] font-semibold text-blue-700 hover:bg-blue-100 transition-colors cursor-pointer"
          >
            <Plus className="h-3.5 w-3.5" />
            New
          </button>
        </div>

        <div className="space-y-1.5 max-h-52 overflow-y-auto pr-0.5">
          {projects.map((proj) => {
            const active = proj.project_id === activeProject?.project_id;
            return (
              <button
                key={proj.project_id}
                type="button"
                onClick={() => {
                  onSelectProject(proj.project_id);
                  onCloseMobile();
                }}
                className={`w-full flex items-start gap-2.5 rounded-lg px-2.5 py-2 text-left transition-colors cursor-pointer ${
                  active
                    ? 'bg-blue-50/80 text-slate-900 border border-blue-200 shadow-2xs'
                    : 'text-slate-600 hover:bg-slate-50 hover:text-slate-900 border border-transparent'
                }`}
              >
                <Cpu className={`mt-0.5 h-4 w-4 shrink-0 ${active ? 'text-blue-600' : 'text-slate-400'}`} />
                <div className="min-w-0 flex-1">
                  <div className="truncate text-xs font-bold">{proj.name}</div>
                  <div className="truncate font-mono text-[10px] text-slate-500">
                    Stage: {proj.stage} · Rev {proj.revision}
                  </div>
                </div>
              </button>
            );
          })}
        </div>
      </div>

      <nav className="flex-1 p-3.5 space-y-1" aria-label="Workspace Views">
        <div className="mb-2 px-1 font-mono text-[11px] font-semibold uppercase tracking-wider text-slate-500">
          Workflow Views
        </div>
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          const active = activeTab === item.id;
          const locked = item.requiresPlan && !hasPlan;

          return (
            <button
              key={item.id}
              type="button"
              disabled={locked}
              title={locked ? 'Complete Architecture Review & Source Analysis first' : item.label}
              onClick={() => {
                onSelectTab(item.id);
                onCloseMobile();
              }}
              className={`w-full flex items-center justify-between rounded-lg px-3 py-2.5 text-xs font-semibold transition-colors ${
                locked
                  ? 'opacity-45 cursor-not-allowed text-slate-400 border border-transparent'
                  : active
                    ? 'bg-blue-50 text-blue-700 border border-blue-200 cursor-pointer'
                    : 'text-slate-700 hover:bg-slate-50 hover:text-slate-900 border border-transparent cursor-pointer'
              }`}
            >
              <span className="flex items-center gap-2.5">
                <Icon className={`h-4 w-4 ${active ? 'text-blue-600' : 'text-slate-400'}`} />
                {item.label}
              </span>
              {locked ? (
                <Lock className="h-3.5 w-3.5 text-slate-400" />
              ) : (
                <>
                  {item.id === 'stride' && (
                    <span className="rounded-full bg-slate-100 border border-slate-200 px-2 py-0.5 font-mono text-[11px] text-slate-700">
                      {threatCount}
                    </span>
                  )}
                  {item.id === 'validation' && failCount > 0 && (
                    <span className="rounded-full bg-rose-50 border border-rose-200 px-2 py-0.5 font-mono text-[11px] text-rose-700">
                      {failCount}
                    </span>
                  )}
                </>
              )}
            </button>
          );
        })}
      </nav>
    </div>
  );

  return (
    <>
      <aside className="hidden lg:block lg:w-72 lg:shrink-0 lg:h-screen lg:sticky lg:top-0 lg:overflow-y-auto">
        {content}
      </aside>

      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden" role="dialog" aria-modal="true">
          <div
            className="fixed inset-0 bg-slate-900/40 backdrop-blur-xs"
            onClick={onCloseMobile}
          />
          <div className="relative z-10 w-72 max-w-[85vw] h-full shadow-xl">{content}</div>
        </div>
      )}
    </>
  );
}
