import React, { useEffect, useMemo, useState } from 'react';
import { Routes, Route, Navigate, useNavigate, useParams } from 'react-router-dom';
import { Menu, Search, Sparkles, RefreshCw, AlertCircle, CheckCircle2 } from 'lucide-react';
import { INITIAL_PROJECTS } from './data/mockProject';
import { threatforgeClient } from './api/threatforgeClient';
import {
  calculateProjectMetrics,
  mockExtractArchitecture,
  mockAnalyzeProject,
  mockValidateProject,
} from './utils/analyzer';
import { WelcomePage } from './pages/WelcomePage';
import { Sidebar } from './components/Sidebar';
import { OverviewCanvas } from './components/OverviewCanvas';
import { ArchitectureReviewView } from './components/ArchitectureReviewView';
import { HungarianMatchingView } from './components/HungarianMatchingView';
import { StrideAttackTreeView } from './components/StrideAttackTreeView';
import { SecurityValidationView } from './components/SecurityValidationView';
import { ExportView } from './components/ExportView';
import { IngestArtifactsView } from './components/IngestArtifactsView';

const VALID_TABS = new Set([
  'overview',
  'review',
  'matching',
  'stride',
  'validation',
  'export',
  'ingest',
]);

const STAGE_STEPS = [
  { id: 'REVIEW', label: '1. Review & Confirm Arch' },
  { id: 'ANALYZED', label: '2. Source Analysis & STRIDE' },
  { id: 'VALIDATED', label: '3. Simulated Validation' },
];

function WorkspaceApp() {
  const { tab } = useParams();
  const navigate = useNavigate();
  const activeTab = VALID_TABS.has(tab) ? tab : 'overview';

  const setActiveTab = (nextTab) => {
    navigate(nextTab === 'overview' ? '/app' : `/app/${nextTab}`);
  };

  const [projects, setProjects] = useState(INITIAL_PROJECTS);
  const [activeProjectId, setActiveProjectId] = useState(INITIAL_PROJECTS[0].project_id);
  const [selectedComponentId, setSelectedComponentId] = useState(
    INITIAL_PROJECTS[0].architecture.components[0]?.id || null
  );
  const [selectedThreatId, setSelectedThreatId] = useState(
    INITIAL_PROJECTS[0].plan?.threats[0]?.id || null
  );
  const [validationThreatFilter, setValidationThreatFilter] = useState(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [isExtracting, setIsExtracting] = useState(false);
  const [isAnalyzing, setIsAnalyzing] = useState(false);
  const [isValidating, setIsValidating] = useState(false);
  const [apiError, setApiError] = useState(null); // { message, retryAction }
  const [pipelineBanner, setPipelineBanner] = useState('');
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [backendStatus, setBackendStatus] = useState({
    connected: false,
    mode: 'Mock Simulation Mode',
  });

  useEffect(() => {
    let active = true;
    threatforgeClient.checkBackendHealth().then((status) => {
      if (active) setBackendStatus(status);
    });
    return () => {
      active = false;
    };
  }, []);

  const activeProject = useMemo(
    () => projects.find((p) => p.project_id === activeProjectId) || projects[0],
    [projects, activeProjectId]
  );

  const metrics = useMemo(() => calculateProjectMetrics(activeProject), [activeProject]);

  const updateActiveProject = (updater) => {
    setProjects((prev) =>
      prev.map((p) => (p.project_id === activeProject.project_id ? updater(p) : p))
    );
  };

  const handleSelectProject = (projectId) => {
    const next = projects.find((p) => p.project_id === projectId);
    setActiveProjectId(projectId);
    setValidationThreatFilter(null);
    setPipelineBanner('');
    setApiError(null);
    if (next) {
      setSelectedComponentId(next.architecture?.components[0]?.id || null);
      setSelectedThreatId(next.plan?.threats[0]?.id || null);
      if (next.stage === 'REVIEW' && !next.plan) {
        setActiveTab('review');
      }
    }
  };

  // Step 1-2: Create project & extract architecture for review
  const handleExtractProject = async (payload) => {
    setApiError(null);
    setIsExtracting(true);
    setPipelineBanner('Extracting architecture components and interfaces (T2)...');

    try {
      let created;
      if (backendStatus.connected) {
        created = await threatforgeClient.createProject({
          name: payload.name,
          target_mcu: payload.targetMcu,
          description: payload.description,
          architecture_filename: payload.architectureFile?.name,
          source_filenames: payload.sourceFiles.map((f) => f.name),
        });
      } else {
        created = mockExtractArchitecture(payload);
      }

      setProjects((prev) => [created, ...prev]);
      setActiveProjectId(created.project_id);
      setSelectedComponentId(created.architecture?.components[0]?.id || null);
      setSelectedThreatId(null);
      setValidationThreatFilter(null);
      setActiveTab('review');
      setPipelineBanner('Architecture extracted. Review, edit, and confirm before running source analysis.');
    } catch (err) {
      setApiError({
        message: `Backend error creating project: ${err.message}`,
        retry: () => handleExtractProject(payload),
      });
    } finally {
      setIsExtracting(false);
    }
  };

  // Step 3-4: Save edited architecture (clears stale analysis & validation results)
  const handleSaveArchitecture = (updatedArch) => {
    updateActiveProject((proj) => ({
      ...proj,
      revision: (proj.revision || 1) + 1,
      stage: 'REVIEW',
      architecture_confirmed: true,
      architecture: updatedArch,
      plan: null,
      validation: null,
    }));
    setPipelineBanner('Architecture saved. Prior analysis & validation cleared—ready for Source Analysis.');
  };

  // Step 5-7: Run Source Analysis (T3)
  const handleRunAnalysis = async (archOverride = null) => {
    setApiError(null);
    setIsAnalyzing(true);
    setPipelineBanner('Running C/C++ source analysis, Hungarian matching, and STRIDE risk scoring...');

    const archToAnalyze = archOverride || activeProject.architecture;

    try {
      let analyzed;
      if (backendStatus.connected) {
        analyzed = await threatforgeClient.analyzeProject(activeProject.project_id, archToAnalyze);
      } else {
        analyzed = mockAnalyzeProject({
          ...activeProject,
          architecture: archToAnalyze,
        });
      }

      updateActiveProject(() => analyzed);
      setSelectedThreatId(analyzed.plan?.threats[0]?.id || null);
      setActiveTab('matching');
      setPipelineBanner(
        `Analysis complete: ${analyzed.plan?.mappings?.length || 0} interfaces mapped, ${analyzed.plan?.threats?.length || 0} STRIDE items.`
      );
    } catch (err) {
      setApiError({
        message: `Backend error during source analysis: ${err.message}`,
        retry: () => handleRunAnalysis(archOverride),
      });
    } finally {
      setIsAnalyzing(false);
    }
  };

  // Step 8-9: Run Simulated Validation (T4)
  const handleRunValidation = async () => {
    if (!activeProject.plan) return;
    setApiError(null);
    setIsValidating(true);
    setPipelineBanner('Running T4 simulated policy validation...');

    try {
      let validated;
      if (backendStatus.connected) {
        validated = await threatforgeClient.validateProject(activeProject);
      } else {
        validated = mockValidateProject(activeProject);
      }

      updateActiveProject(() => validated);
      setPipelineBanner(
        `Validation complete: ${validated.validation?.summary?.pass_count || 0} PASS, ${validated.validation?.summary?.fail_count || 0} FAIL.`
      );
    } catch (err) {
      setApiError({
        message: `Backend error during validation: ${err.message}`,
        retry: handleRunValidation,
      });
    } finally {
      setIsValidating(false);
    }
  };

  const handleUpdateThreatStatus = (threatId, nextStatus) => {
    updateActiveProject((proj) => ({
      ...proj,
      plan: {
        ...proj.plan,
        threats: proj.plan.threats.map((t) =>
          t.id === threatId ? { ...t, status: nextStatus } : t
        ),
      },
    }));
  };

  const handleJumpToThreat = (threatId) => {
    setSelectedThreatId(threatId);
    setActiveTab('stride');
  };

  const handleJumpToValidation = (threatId) => {
    setValidationThreatFilter(threatId);
    setActiveTab('validation');
  };

  const searchSupported = ['overview', 'review', 'matching', 'stride', 'validation'].includes(
    activeTab
  );

  return (
    <div className="min-h-screen lg:h-screen lg:overflow-hidden w-full flex bg-slate-50 text-slate-900">
      <Sidebar
        projects={projects}
        activeProject={activeProject}
        onSelectProject={handleSelectProject}
        activeTab={activeTab}
        onSelectTab={setActiveTab}
        onOpenNewProject={() => setActiveTab('ingest')}
        threatCount={activeProject.plan?.threats?.length || 0}
        failCount={metrics.failCount}
        mobileOpen={mobileMenuOpen}
        onCloseMobile={() => setMobileMenuOpen(false)}
      />

      <div
        className={`flex-1 flex flex-col min-w-0 w-full lg:h-screen ${
          activeTab === 'ingest' ? 'lg:overflow-hidden' : 'lg:overflow-y-auto'
        }`}
      >
        <header className="sticky top-0 z-30 bg-white/95 backdrop-blur-md">
          {/* Top Title Row */}
          <div className="h-[76px] border-b border-slate-200 flex items-center justify-between gap-3 px-4 sm:px-6 lg:px-8">
            <div className="flex items-center gap-3 min-w-0">
              <button
                type="button"
                onClick={() => setMobileMenuOpen(true)}
                className="rounded-lg border border-slate-200 bg-white p-2 text-slate-700 hover:bg-slate-50 lg:hidden cursor-pointer"
                aria-label="Open navigation menu"
              >
                <Menu className="h-5 w-5" />
              </button>
              <div className="min-w-0">
                <h1 className="truncate font-display text-base sm:text-lg font-bold text-slate-900">
                  {activeProject.name}
                </h1>
                <p className="truncate text-xs text-slate-500 mt-0.5">{activeProject.description}</p>
              </div>
            </div>
          </div>

          {/* Action & Search Toolbar Row */}
          <div className="border-b border-slate-200 bg-slate-50/75 px-4 sm:px-6 lg:px-8 py-2.5 flex flex-wrap items-center justify-between gap-3">
            {searchSupported ? (
              <div className="relative flex-1 min-w-[220px] max-w-md">
                <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-slate-400" />
                <input
                  type="search"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  placeholder="Search components, interfaces, functions, threats..."
                  className="w-full rounded-lg border border-slate-200 bg-white pl-9 pr-3 py-1.5 font-mono text-xs text-slate-900 placeholder:text-slate-400 focus:border-blue-600 focus:outline-none"
                />
              </div>
            ) : (
              <div className="font-mono text-xs text-slate-500">
                Mode: <strong className="text-slate-700">{backendStatus.mode}</strong>
              </div>
            )}

            <div className="flex items-center gap-2.5 ml-auto">
              <button
                type="button"
                onClick={() => handleRunAnalysis()}
                disabled={isAnalyzing || !activeProject.architecture_confirmed}
                title={
                  !activeProject.architecture_confirmed
                    ? 'Confirm architecture in Review & Edit Arch first'
                    : 'Run source analysis'
                }
                className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3.5 py-1.5 font-mono text-xs font-semibold text-slate-700 hover:bg-slate-50 disabled:opacity-50 cursor-pointer transition-colors"
              >
                <RefreshCw className={`h-3.5 w-3.5 text-blue-600 ${isAnalyzing ? 'animate-spin' : ''}`} />
                {isAnalyzing ? 'Analyzing...' : 'Run Analysis'}
              </button>

              <button
                type="button"
                onClick={() => setActiveTab('ingest')}
                className="inline-flex items-center gap-1.5 rounded-lg bg-blue-600 px-4 py-1.5 font-mono text-xs font-semibold text-white shadow-sm hover:bg-blue-700 cursor-pointer transition-colors"
              >
                <Sparkles className="h-3.5 w-3.5" />
                Upload / New Project
              </button>
            </div>
          </div>

          {apiError && (
            <div className="border-b border-rose-200 bg-rose-50 px-6 lg:px-8 py-2.5 flex items-center justify-between gap-3 text-xs text-rose-800">
              <span className="inline-flex items-center gap-2 font-mono font-semibold">
                <AlertCircle className="h-4 w-4 shrink-0" />
                {apiError.message}
              </span>
              <button
                type="button"
                onClick={apiError.retry}
                className="rounded border border-rose-300 bg-white px-3 py-1 font-mono text-xs font-semibold text-rose-700 hover:bg-rose-100 cursor-pointer"
              >
                Retry
              </button>
            </div>
          )}

          {pipelineBanner && !apiError && (
            <div className="border-b border-blue-100 bg-blue-50/80 px-6 lg:px-8 py-2 font-mono text-xs font-medium text-blue-800">
              {pipelineBanner}
            </div>
          )}
        </header>

        <main
          className={`flex-1 w-full ${
            activeTab === 'ingest' ? 'p-4 sm:p-5 min-h-0 flex flex-col' : 'p-4 sm:p-6 lg:p-8'
          }`}
        >
          {activeTab === 'overview' && (
            <OverviewCanvas
              project={activeProject}
              metrics={metrics}
              selectedComponentId={selectedComponentId}
              onSelectComponent={setSelectedComponentId}
              onSelectThreat={handleJumpToThreat}
              onNavigateTab={setActiveTab}
              searchQuery={searchQuery}
            />
          )}

          {activeTab === 'review' && (
            <ArchitectureReviewView
              project={activeProject}
              onSaveArchitecture={handleSaveArchitecture}
              onConfirmAndAnalyze={handleRunAnalysis}
              isAnalyzing={isAnalyzing}
              searchQuery={searchQuery}
            />
          )}

          {activeTab === 'matching' && (
            <HungarianMatchingView
              project={activeProject}
              onSelectInterfaceComponent={(compId) => {
                setSelectedComponentId(compId);
                setActiveTab('overview');
              }}
              searchQuery={searchQuery}
            />
          )}

          {activeTab === 'stride' && (
            <StrideAttackTreeView
              project={activeProject}
              selectedThreatId={selectedThreatId}
              onSelectThreat={setSelectedThreatId}
              onUpdateThreatStatus={handleUpdateThreatStatus}
              onJumpToValidation={handleJumpToValidation}
              searchQuery={searchQuery}
              onClearSearch={() => setSearchQuery('')}
            />
          )}

          {activeTab === 'validation' && (
            <SecurityValidationView
              project={activeProject}
              metrics={metrics}
              selectedThreatFilterId={validationThreatFilter}
              onClearThreatFilter={() => setValidationThreatFilter(null)}
              onRunValidation={handleRunValidation}
              isValidating={isValidating}
              searchQuery={searchQuery}
            />
          )}

          {activeTab === 'export' && <ExportView project={activeProject} />}

          {activeTab === 'ingest' && (
            <IngestArtifactsView
              onExtractProject={handleExtractProject}
              onCancel={() => setActiveTab('overview')}
              isLoading={isExtracting}
            />
          )}
        </main>
      </div>
    </div>
  );
}

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<WelcomePage />} />
      <Route path="/app" element={<WorkspaceApp />} />
      <Route path="/app/:tab" element={<WorkspaceApp />} />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
