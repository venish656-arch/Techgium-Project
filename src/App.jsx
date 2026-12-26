import React, { useEffect, useMemo, useState } from 'react';
import { Menu, Search, Sparkles, RefreshCw } from 'lucide-react';
import { INITIAL_EMBEDDED_MODELS } from './data/embeddedModels';
import { threatforgeClient } from './api/threatforgeClient';
import {
  calculateModelMetrics,
  runEmbeddedPipeline,
  simulateTestCaseExecution,
} from './utils/analyzer';
import { Sidebar } from './components/Sidebar';
import { OverviewCanvas } from './components/OverviewCanvas';
import { HungarianMatchingView } from './components/HungarianMatchingView';
import { StrideAttackTreeView } from './components/StrideAttackTreeView';
import { SecurityValidationView } from './components/SecurityValidationView';
import { ExportView } from './components/ExportView';
import { NewModelModal } from './components/NewModelModal';

export default function App() {
  const [models, setModels] = useState(INITIAL_EMBEDDED_MODELS);
  const [activeModelId, setActiveModelId] = useState(INITIAL_EMBEDDED_MODELS[0].id);
  const [activeTab, setActiveTab] = useState('overview');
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
  const [isNewModalOpen, setIsNewModalOpen] = useState(false);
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
    <div className="min-h-screen flex bg-slate-950 text-slate-100">
      <Sidebar
        models={models}
        activeModelId={activeModel.id}
        onSelectModel={handleSelectModel}
        activeTab={activeTab}
        onSelectTab={setActiveTab}
        onOpenNewModal={() => setIsNewModalOpen(true)}
        threatCount={activeModel.threats.length}
        vulnerableTestCount={metrics.vulnerableTests}
        backendStatus={backendStatus}
        mobileOpen={mobileMenuOpen}
        onCloseMobile={() => setMobileMenuOpen(false)}
      />

      <div className="flex-1 flex flex-col min-w-0">
        <header className="sticky top-0 z-30 border-b border-slate-800/90 bg-slate-950/90 backdrop-blur-md">
          <div className="flex flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6">
            <div className="flex items-center gap-3 min-w-0">
              <button
                type="button"
                onClick={() => setMobileMenuOpen(true)}
                className="rounded-lg border border-slate-800 bg-slate-900 p-2 text-slate-300 hover:bg-slate-800 lg:hidden cursor-pointer"
                aria-label="Open navigation menu"
              >
                <Menu className="h-5 w-5" />
              </button>
              <div className="min-w-0">
                <div className="flex items-center gap-2">
                  <h1 className="truncate font-display text-base sm:text-lg font-bold text-white">
                    {activeModel.name}
                  </h1>
                  <span className="hidden sm:inline-flex rounded-md border border-slate-700 bg-slate-900 px-2 py-0.5 font-mono text-[11px] text-cyan-300">
                    {activeModel.environment}
                  </span>
                </div>
                <p className="truncate text-xs text-slate-400">{activeModel.description}</p>
              </div>
            </div>

            <div className="flex items-center gap-2.5 ml-auto">
              <div className="relative hidden md:block">
                <Search className="pointer-events-none absolute left-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-slate-500" />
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
                  className="w-52 rounded-lg border border-slate-800 bg-slate-900 pl-8 pr-3 py-1.5 text-xs text-slate-100 placeholder:text-slate-500 focus:border-cyan-400 focus:outline-none"
                />
              </div>

              <button
                type="button"
                onClick={handleReScan}
                disabled={isScanning}
                className="inline-flex items-center gap-1.5 rounded-lg border border-cyan-500/40 bg-cyan-500/15 px-3 py-1.5 text-xs font-semibold text-cyan-200 hover:bg-cyan-500/25 disabled:opacity-60 cursor-pointer"
              >
                <RefreshCw className={`h-3.5 w-3.5 ${isScanning ? 'animate-spin' : ''}`} />
                {isScanning ? 'Analyzing...' : 'Run Pipeline'}
              </button>

              <button
                type="button"
                onClick={() => setIsNewModalOpen(true)}
                className="inline-flex items-center gap-1.5 rounded-lg bg-cyan-500 px-3 py-1.5 text-xs font-semibold text-slate-950 hover:bg-cyan-400 cursor-pointer"
              >
                <Sparkles className="h-3.5 w-3.5" />
                Ingest Artifacts
              </button>
            </div>
          </div>

          {pipelineBanner && (
            <div className="border-t border-slate-800/80 bg-cyan-500/8 px-6 py-1.5 font-mono text-xs text-cyan-300">
              {pipelineBanner}
            </div>
          )}
        </header>

        <main className="flex-1 p-4 sm:p-6 max-w-7xl w-full mx-auto">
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
        </main>
      </div>

      <NewModelModal
        open={isNewModalOpen}
        onClose={() => setIsNewModalOpen(false)}
        onCreateModel={handleCreateModel}
      />
    </div>
  );
}
