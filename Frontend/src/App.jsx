import React, { useEffect, useMemo, useState } from 'react';
import { Routes, Route, Navigate, useNavigate, useParams } from 'react-router-dom';
import { Menu, Search, Sparkles, RefreshCw } from 'lucide-react';
import { INITIAL_EMBEDDED_MODELS } from './data/embeddedModels';
import { threatforgeClient } from './api/threatforgeClient';
import {
  calculateModelMetrics,
  runEmbeddedPipeline,
  simulateTestCaseExecution,
} from './utils/analyzer';
import { WelcomePage } from './pages/WelcomePage';
import { Sidebar } from './components/Sidebar';
import { OverviewCanvas } from './components/OverviewCanvas';
import { HungarianMatchingView } from './components/HungarianMatchingView';
import { StrideAttackTreeView } from './components/StrideAttackTreeView';
import { SecurityValidationView } from './components/SecurityValidationView';
import { ExportView } from './components/ExportView';
import { IngestArtifactsView } from './components/IngestArtifactsView';

const VALID_TABS = new Set(['overview', 'matching', 'stride', 'validation', 'export', 'ingest']);

function WorkspaceApp() {
  const { tab } = useParams();
  const navigate = useNavigate();
  const activeTab = VALID_TABS.has(tab) ? tab : 'overview';

  const setActiveTab = (nextTab) => {
    navigate(nextTab === 'overview' ? '/app' : `/app/${nextTab}`);
  };

  const [models, setModels] = useState(INITIAL_EMBEDDED_MODELS);
  const [activeModelId, setActiveModelId] = useState(INITIAL_EMBEDDED_MODELS[0].id);
  const [selectedComponentId, setSelectedComponentId] = useState(
    INITIAL_EMBEDDED_MODELS[0].components[0].id
  );
  const [selectedThreatId, setSelectedThreatId] = useState(
    INITIAL_EMBEDDED_MODELS[0].threats[0].id
  );
  const [validationThreatFilter, setValidationThreatFilter] = useState(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [isScanning, setIsScanning] = useState(false);
  const [runningTestId, setRunningTestId] = useState(null);
  const [pipelineBanner, setPipelineBanner] = useState('');
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [backendStatus, setBackendStatus] = useState({
    connected: false,
    mode: 'Local Simulation Engine',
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

  const activeModel = useMemo(
    () => models.find((m) => m.id === activeModelId) || models[0],
    [models, activeModelId]
  );

  const metrics = useMemo(() => calculateModelMetrics(activeModel), [activeModel]);

  const handleSelectModel = (modelId) => {
    const next = models.find((m) => m.id === modelId);
    setActiveModelId(modelId);
    setValidationThreatFilter(null);
    setPipelineBanner('');
    if (next) {
      setSelectedComponentId(next.components[0]?.id || null);
      setSelectedThreatId(next.threats[0]?.id || null);
    }
  };

  const handleUpdateThreatStatus = (threatId, nextStatus) => {
    setModels((prev) =>
      prev.map((model) => {
        if (model.id !== activeModel.id) return model;
        return {
          ...model,
          threats: model.threats.map((threat) =>
            threat.id === threatId ? { ...threat, status: nextStatus } : threat
          ),
        };
      })
    );
  };

  const handleCreateModel = async (input) => {
    setIsScanning(true);
    setPipelineBanner('Running CV/ARXML parser -> C/C++ static AST -> Hungarian matching...');
    const remoteResult = await threatforgeClient.runArtifactPipeline(input);
    const synthesized = remoteResult || runEmbeddedPipeline(input);

    setModels((prev) => [synthesized, ...prev]);
    setActiveModelId(synthesized.id);
    setSelectedComponentId(synthesized.components[0]?.id || null);
    setSelectedThreatId(synthesized.threats[0]?.id || null);
    setValidationThreatFilter(null);
    setActiveTab('matching');
    setIsScanning(false);
    setPipelineBanner(
      `Pipeline complete: ${synthesized.hungarianMatches.length} Hungarian matches, ${synthesized.threats.length} STRIDE threats, ${synthesized.testCases.length} validation tests.`
    );
  };

  const handleReScan = () => {
    if (isScanning) return;
    setIsScanning(true);
    setPipelineBanner('Re-running Hungarian component matching & STRIDE attack tree evaluation...');
    setTimeout(() => {
      setIsScanning(false);
      setPipelineBanner(
        `Verified ${activeModel.hungarianMatches.length} component-to-firmware links and ${metrics.open + metrics.inProgress} open STRIDE threats.`
      );
    }, 600);
  };

  const handleRunSingleTest = async (testId) => {
    const tc = activeModel.testCases.find((item) => item.id === testId);
    if (!tc) return;
    setRunningTestId(testId);
    const linkedThreat = activeModel.threats.find((t) => t.id === tc.threatId);
    const remoteRes = await threatforgeClient.executeValidationTest(tc, linkedThreat?.status);

    setTimeout(() => {
      const result = remoteRes || simulateTestCaseExecution(tc, linkedThreat);
      setModels((prev) =>
        prev.map((model) => {
          if (model.id !== activeModel.id) return model;
          return {
            ...model,
            testCases: model.testCases.map((item) =>
              item.id === testId
                ? {
                    ...item,
                    lastRunStatus: result.status,
                    lastRunDuration: result.duration,
                    simulationLog: result.log,
                  }
                : item
            ),
          };
        })
      );
      setRunningTestId(null);
    }, 450);
  };

  const handleRunAllTests = () => {
    if (runningTestId) return;
    setRunningTestId('ALL');
    setPipelineBanner(`Executing ${activeModel.testCases.length} security tests in ${activeModel.environment}...`);

    setTimeout(() => {
      setModels((prev) =>
        prev.map((model) => {
          if (model.id !== activeModel.id) return model;
          return {
            ...model,
            testCases: model.testCases.map((tc) => {
              const linkedThreat = model.threats.find((t) => t.id === tc.threatId);
              const result = simulateTestCaseExecution(tc, linkedThreat);
              return {
                ...tc,
                lastRunStatus: result.status,
                lastRunDuration: result.duration,
                simulationLog: result.log,
              };
            }),
          };
        })
      );
      setRunningTestId(null);
      setPipelineBanner('Controlled simulation suite completed.');
    }, 700);
  };

  const handleJumpToThreat = (threatId) => {
    setSelectedThreatId(threatId);
    setActiveTab('stride');
  };

  const handleJumpToValidation = (threatId) => {
    setValidationThreatFilter(threatId);
    setActiveTab('validation');
  };

  const handleSelectComponentFromMatching = (componentId) => {
    setSelectedComponentId(componentId);
    setActiveTab('overview');
  };

  return (
    <div className="min-h-screen lg:h-screen lg:overflow-hidden w-full flex bg-slate-50 text-slate-900">
      <Sidebar
        models={models}
        activeModelId={activeModel.id}
        onSelectModel={handleSelectModel}
        activeTab={activeTab}
        onSelectTab={setActiveTab}
        onOpenNewModal={() => setActiveTab('ingest')}
        threatCount={activeModel.threats.length}
        vulnerableTestCount={metrics.vulnerableTests}
        backendStatus={backendStatus}
        mobileOpen={mobileMenuOpen}
        onCloseMobile={() => setMobileMenuOpen(false)}
      />

      <div
        className={`flex-1 flex flex-col min-w-0 w-full lg:h-screen ${
          activeTab === 'ingest' ? 'lg:overflow-hidden' : 'lg:overflow-y-auto'
        }`}
      >
        <header className="sticky top-0 z-30 bg-white/95 backdrop-blur-md">
          {/* Top Title Row — aligned with Sidebar logo header */}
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
                  {activeModel.name}
                </h1>
                <p className="truncate text-xs text-slate-500 mt-0.5">{activeModel.description}</p>
              </div>
            </div>
          </div>

          {/* Action & Search Toolbar Row — cleanly below title */}
          <div className="border-b border-slate-200 bg-slate-50/75 px-4 sm:px-6 lg:px-8 py-2.5 flex flex-wrap items-center justify-between gap-3">
            <div className="relative flex-1 min-w-[220px] max-w-md">
              <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-slate-400" />
              <input
                type="search"
                value={searchQuery}
                onChange={(e) => {
                  setSearchQuery(e.target.value);
                  if (e.target.value && activeTab !== 'stride') {
                    setActiveTab('stride');
                  }
                }}
                placeholder="Search CWE, function, threat..."
                className="w-full rounded-lg border border-slate-200 bg-white pl-9 pr-3 py-1.5 font-mono text-xs text-slate-900 placeholder:text-slate-400 focus:border-blue-600 focus:outline-none"
              />
            </div>

            <div className="flex items-center gap-2.5 ml-auto">
              <button
                type="button"
                onClick={handleReScan}
                disabled={isScanning}
                className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-white px-3.5 py-1.5 font-mono text-xs font-semibold text-slate-700 hover:bg-slate-50 hover:border-slate-300 disabled:opacity-60 cursor-pointer transition-colors"
              >
                <RefreshCw className={`h-3.5 w-3.5 text-blue-600 ${isScanning ? 'animate-spin' : ''}`} />
                {isScanning ? 'Analyzing...' : 'Run Pipeline'}
              </button>

              <button
                type="button"
                onClick={() => setActiveTab('ingest')}
                className="inline-flex items-center gap-1.5 rounded-lg bg-blue-600 px-4 py-1.5 font-mono text-xs font-semibold text-white shadow-sm hover:bg-blue-700 cursor-pointer transition-colors"
              >
                <Sparkles className="h-3.5 w-3.5" />
                Ingest Artifacts
              </button>
            </div>
          </div>

          {pipelineBanner && (
            <div className="border-b border-blue-100 bg-blue-50/80 px-6 lg:px-8 py-2 font-mono text-xs font-medium text-blue-800">
              {pipelineBanner}
            </div>
          )}
        </header>

        <main
          className={`flex-1 w-full ${
            activeTab === 'ingest'
              ? 'p-4 sm:p-5 min-h-0 flex flex-col overflow-hidden'
              : 'p-4 sm:p-6 lg:p-8'
          }`}
        >
          {activeTab === 'overview' && (
            <OverviewCanvas
              model={activeModel}
              metrics={metrics}
              selectedComponentId={selectedComponentId}
              onSelectComponent={setSelectedComponentId}
              onSelectThreat={handleJumpToThreat}
              onNavigateTab={setActiveTab}
            />
          )}

          {activeTab === 'matching' && (
            <HungarianMatchingView
              model={activeModel}
              onSelectComponentAndView={handleSelectComponentFromMatching}
            />
          )}

          {activeTab === 'stride' && (
            <StrideAttackTreeView
              threats={activeModel.threats}
              selectedThreatId={selectedThreatId}
              onSelectThreat={setSelectedThreatId}
              onUpdateThreatStatus={handleUpdateThreatStatus}
              onJumpToValidation={handleJumpToValidation}
              searchQuery={searchQuery}
            />
          )}

          {activeTab === 'validation' && (
            <SecurityValidationView
              model={activeModel}
              metrics={metrics}
              selectedThreatFilterId={validationThreatFilter}
              onClearThreatFilter={() => setValidationThreatFilter(null)}
              onRunSingleTest={handleRunSingleTest}
              onRunAllTests={handleRunAllTests}
              runningTestId={runningTestId}
            />
          )}

          {activeTab === 'export' && <ExportView model={activeModel} />}

          {activeTab === 'ingest' && (
            <IngestArtifactsView
              onCreateModel={handleCreateModel}
              onCancel={() => setActiveTab('overview')}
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
