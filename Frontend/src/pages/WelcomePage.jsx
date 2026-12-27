import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  ShieldAlert,
  ArrowRight,
  GitMerge,
  Network,
  FlaskConical,
  Sparkles,
  FileCode2,
  Activity,
  ChevronRight,
  Layers,
  Play,
  Pause,
  RotateCcw,
  ShieldCheck,
  Terminal,
} from 'lucide-react';
import { AnimatedNumber } from '../components/AnimatedNumber';

const FLOW_NODES = [
  {
    id: 'ota',
    step: '1. INGRESS',
    label: 'OTA Update Port',
    sublabel: 'Untrusted Input',
    x: 24,
    y: 94,
    cwe: 'CWE-345',
    fn: 'Ota_ReceivePacket()',
    errorTitle: 'Unverified Payload Accepted',
    errorText: 'An attacker sends an oversized, unsigned diagnostic packet over the OTA / OBD-II port without signature verification.',
    fixTitle: 'ThreatForge Fix: ECDSA Signature Gate',
    fixText: 'ThreatForge flags the missing check and enforces ECDSA-P256 verification before any packet enters the ECU.',
  },
  {
    id: 'ecu',
    step: '2. VULNERABLE ECU',
    label: 'Central Zonal ECU',
    sublabel: 'AURIX TC397 Firmware',
    x: 237,
    y: 94,
    cwe: 'CWE-120',
    fn: 'Uds_HandleDiagRequest()',
    errorTitle: 'Buffer Overflow Error (CWE-120)',
    errorText: 'Unbounded memcpy() copies the oversized packet into a 64-byte stack buffer, letting an attacker hijack ECU execution.',
    fixTitle: 'ThreatForge Fix: Bounds Check + Patch Verified',
    fixText: 'ThreatForge links this ECU to Uds_HandleDiagRequest() via Hungarian Matching, adds a strict length check, and verifies it in HIL simulation.',
  },
  {
    id: 'mcu',
    step: '3. SAFETY TARGET',
    label: 'Safety Braking MCU',
    sublabel: 'Protected Actuator',
    x: 450,
    y: 94,
    cwe: 'ISO 21434',
    fn: 'Safety_BrakeControl()',
    errorTitle: 'At Risk of Spoofed Brake Command',
    errorText: 'If the Central ECU is compromised, malicious CAN-FD frames can reach the Safety Braking MCU.',
    fixTitle: 'ThreatForge Fix: Hardware MPU + SecOC',
    fixText: 'ThreatForge validates SecOC message authentication and MPU isolation so zero unauthenticated commands reach the brakes.',
  },
];

const PIPELINE_STAGES = [
  {
    step: '01',
    id: 'parser',
    title: 'CV & ARXML Parser',
    subtitle: 'Multimodal Architecture Ingestion',
    icon: Layers,
    image: '/images/cv-blueprint.jpg',
    imageCaption: 'Computer Vision ECU & Bus Topology Extraction',
    metricLabel: 'Nodes Extracted',
    metricValue: 18,
    metricSuffix: ' ECUs',
    description:
      'Extracts ECUs, communication buses, and trust boundaries from system block diagrams via Computer Vision alongside AUTOSAR XML (.arxml) topology files.',
  },
  {
    step: '02',
    id: 'hungarian',
    title: 'Hungarian Matching',
    subtitle: 'O(n³) Bipartite Graph Alignment',
    icon: GitMerge,
    image: '/images/ecu-hardware.jpg',
    imageCaption: 'Silicon Pin & Firmware Symbol Bipartite Linking',
    metricLabel: 'Match Confidence',
    metricValue: 96.4,
    metricDecimals: 1,
    metricSuffix: '%',
    description:
      'Solves the optimal 1-to-1 assignment between architectural components and static-analyzed C/C++ firmware functions using symbol similarity and RTE port bindings.',
  },
  {
    step: '03',
    id: 'stride',
    title: 'STRIDE Attack Trees',
    subtitle: 'Deterministic Threat Synthesis',
    icon: Network,
    image: '/images/zonal-architecture.jpg',
    imageCaption: 'Zonal Gateway & BMS Trust Boundary Mapping',
    metricLabel: 'Attack Paths Mapped',
    metricValue: 24,
    metricSuffix: ' Trees',
    description:
      'Maps matched firmware CWEs and bus exposures into structured STRIDE threat models and multi-branch AND/OR attack trees aligned with ISO/SAE 21434.',
  },
  {
    step: '04',
    id: 'validation',
    title: 'Simulation Validation',
    subtitle: 'Controlled Testbed Verification',
    icon: FlaskConical,
    image: '/images/hil-testbed.jpg',
    imageCaption: 'HIL & QEMU Virtual CAN-FD Fault Injection',
    metricLabel: 'Exploits Verified',
    metricValue: 100,
    metricSuffix: '%',
    description:
      'Generates executable security test cases and runs controlled fault-injection & bus-spoofing simulations to prove exploitability or confirm mitigations.',
  },
];

const HUNGARIAN_DEMO_PAIRS = [
  { swc: 'UdsDiag_Manager', fn: 'Uds_HandleDiagRequest()', cwe: 'CWE-120', score: 96 },
  { swc: 'OtaBootloader_Swc', fn: 'Boot_VerifyOtaSignature()', cwe: 'CWE-345', score: 94 },
  { swc: 'CanGateway_Swc', fn: 'CanGw_ForwardFrame()', cwe: 'CWE-287', score: 97 },
  { swc: 'Safety_Actuator_Core', fn: 'Safety_TorqueLimiter()', cwe: 'CWE-306', score: 98 },
];

const SHOWCASE_VISUALS = [
  {
    title: 'Embedded Silicon & PCB Inspection',
    tag: 'HARDWARE LAYER',
    image: '/images/ecu-hardware.jpg',
    caption: 'Maps physical microcontroller pins, JTAG headers, and SPI/CAN interfaces directly to firmware handlers.',
  },
  {
    title: 'Zonal Gateway & EV BMS Cutaway',
    tag: 'TRUST BOUNDARIES',
    image: '/images/zonal-architecture.jpg',
    caption: 'Visualizes cross-domain isolation between Untrusted OTA ingress, DMZ gateways, and Safety MCUs.',
  },
  {
    title: 'Hardware-in-the-Loop (HIL) Testbed',
    tag: 'VALIDATION HARNESS',
    image: '/images/hil-testbed.jpg',
    caption: 'Executes deterministic bus-spoofing and UDS fuzzing against virtual CAN-FD and QEMU targets.',
  },
];

export function WelcomePage() {
  const [selectedNodeId, setSelectedNodeId] = useState('ecu');
  const [simulationMode, setSimulationMode] = useState('attack'); // 'attack' | 'mitigated'
  const [activeStageIdx, setActiveStageIdx] = useState(0);
  const [refreshKey, setRefreshKey] = useState(0);
  const [selectedPairIdx, setSelectedPairIdx] = useState(0);
  const [hilPatched, setHilPatched] = useState(false);

  const [liveTelemetry, setLiveTelemetry] = useState(() => ({
    taraCoverage: Number((93.8 + Math.random() * 1.4).toFixed(1)),
    synthesisLatency: Number((1.2 + Math.random() * 0.5).toFixed(1)),
    isoCompliance: 21434,
  }));

  const handleReplayFlow = () => {
    setActiveStageIdx(0);
    setRefreshKey((k) => k + 1);
    setLiveTelemetry({
      taraCoverage: Number((93.8 + Math.random() * 1.4).toFixed(1)),
      synthesisLatency: Number((1.2 + Math.random() * 0.5).toFixed(1)),
      isoCompliance: 21434,
    });
  };

  const selectedNode = FLOW_NODES.find((n) => n.id === selectedNodeId) || FLOW_NODES[1];
  const activeStage = PIPELINE_STAGES[activeStageIdx] || PIPELINE_STAGES[0];
  const isAttackMode = simulationMode === 'attack';
  const activeScenario = { label: 'ADAS Zonal Gateway', mcu: 'Infineon AURIX TC397', nodes: FLOW_NODES };

  return (
    <div className="min-h-screen w-full bg-slate-50 text-slate-900 flex flex-col">
      {/* Dedicated Separated Brand Bar */}
      <div className="w-full border-b border-slate-200 bg-white px-6 lg:px-12 py-3.5">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-blue-600 text-white shadow-sm">
            <ShieldAlert className="h-5 w-5" />
          </div>
          <div>
            <span className="font-display text-lg font-bold tracking-tight text-slate-900">
              ThreatForge AI
            </span>
            <span className="block font-mono text-[10px] uppercase tracking-wider text-blue-600 font-semibold">
              Embedded Security &amp; TARA Automation
            </span>
          </div>
        </div>
      </div>

      {/* Full-Width Hero Section with Interactive Hardware-to-Firmware Graph */}
      <section id="architecture" className="w-full bg-cyber-grid-light border-b border-slate-200">
        <div className="w-full px-6 lg:px-12 py-10 lg:py-14 grid grid-cols-1 xl:grid-cols-12 gap-10 lg:gap-12 items-center">
          {/* Left Editorial Column */}
          <div className="xl:col-span-5 space-y-6">
            <div className="inline-flex items-center gap-2 rounded-full border border-blue-200 bg-blue-50 px-3.5 py-1.5 font-mono text-xs font-semibold text-blue-700">
              <Sparkles className="h-3.5 w-3.5" />
              SILICON-TO-FIRMWARE THREAT VALIDATION
            </div>

            <h1 className="font-display text-3xl sm:text-4xl lg:text-5xl font-bold leading-tight tracking-tight text-slate-900">
              From Silicon Topology to Validated{' '}
              <span className="text-blue-600 underline decoration-blue-200 decoration-4 underline-offset-4">
                STRIDE Security
              </span>
            </h1>

            <p className="text-base lg:text-lg leading-relaxed text-slate-600">
              ThreatForge AI bridges embedded hardware diagrams, AUTOSAR XML architectures, and
              C/C++ firmware. Using Hungarian bipartite matching, it synthesizes deterministic
              attack trees and validates exploits in a controlled simulation testbed.
            </p>

            <div className="flex flex-wrap items-center gap-4 pt-1">
              <Link
                to="/app"
                className="inline-flex items-center gap-2.5 rounded-lg bg-blue-600 px-6 py-3.5 font-mono text-sm font-semibold text-white shadow-md shadow-blue-600/15 hover:bg-blue-700 transition-all"
              >
                Enter ThreatForge App
                <ArrowRight className="h-4 w-4" />
              </Link>
              <a
                href="#pipeline"
                className="inline-flex items-center gap-2 rounded-lg border border-slate-300 bg-white px-5 py-3.5 font-mono text-sm font-semibold text-slate-800 hover:bg-slate-50 transition-colors"
              >
                Explore Interactive Flow
              </a>
            </div>

            <div className="pt-4 grid grid-cols-3 gap-4 border-t border-slate-200/80">
              <div>
                <div className="font-mono text-xs text-slate-500">TARA COVERAGE</div>
                <div className="mt-1 font-display text-xl font-bold text-blue-700">
                  <AnimatedNumber
                    value={liveTelemetry.taraCoverage}
                    decimals={1}
                    suffix="%"
                    refreshKey={refreshKey}
                  />
                </div>
              </div>
              <div>
                <div className="font-mono text-xs text-slate-500">SYNTHESIS TIME</div>
                <div className="mt-1 font-display text-xl font-bold text-teal-700">
                  <AnimatedNumber
                    value={liveTelemetry.synthesisLatency}
                    decimals={1}
                    prefix="< "
                    suffix="s"
                    refreshKey={refreshKey}
                  />
                </div>
              </div>
              <div>
                <div className="font-mono text-xs text-slate-500">COMPLIANCE</div>
                <div className="mt-1 font-display text-xl font-bold text-slate-900">
                  ISO{' '}
                  <AnimatedNumber
                    value={liveTelemetry.isoCompliance}
                    decimals={0}
                    refreshKey={refreshKey}
                  />
                </div>
              </div>
            </div>
          </div>

          {/* Right Interactive Graphic Column */}
          <div className="xl:col-span-7">
            <div className="editorial-card rounded-2xl overflow-hidden">
              {/* Simple Single-Scenario Interactive Flowchart Header */}
              <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-200 bg-slate-50/80 px-5 py-3.5">
                <div className="flex items-center gap-2.5">
                  <span className="relative flex h-2.5 w-2.5">
                    <span
                      className={`animate-ping absolute inline-flex h-full w-full rounded-full opacity-75 ${
                        isAttackMode ? 'bg-rose-500' : 'bg-teal-500'
                      }`}
                    />
                    <span
                      className={`relative inline-flex rounded-full h-2.5 w-2.5 ${
                        isAttackMode ? 'bg-rose-600' : 'bg-teal-600'
                      }`}
                    />
                  </span>
                  <span className="font-mono text-xs font-bold text-slate-800">
                    SCENARIO: ADAS OTA BUFFER OVERFLOW → THREATFORGE FIX
                  </span>
                </div>

                <div className="inline-flex rounded-lg border border-slate-200 bg-white p-1">
                  <button
                    type="button"
                    onClick={() => setSimulationMode('attack')}
                    className={`rounded-md px-3 py-1 font-mono text-[11px] font-semibold transition-colors cursor-pointer ${
                      isAttackMode
                        ? 'bg-rose-50 text-rose-700 border border-rose-200'
                        : 'text-slate-600 hover:text-slate-900'
                    }`}
                  >
                    1. See Error Path
                  </button>
                  <button
                    type="button"
                    onClick={() => setSimulationMode('mitigated')}
                    className={`rounded-md px-3 py-1 font-mono text-[11px] font-semibold transition-colors cursor-pointer ${
                      !isAttackMode
                        ? 'bg-teal-50 text-teal-700 border border-teal-200'
                        : 'text-slate-600 hover:text-slate-900'
                    }`}
                  >
                    2. How ThreatForge Fixes It
                  </button>
                </div>
              </div>

              {/* Simple Linear 3-Step Flowchart SVG */}
              <div className="p-5 bg-white">
                <div className="relative w-full rounded-xl border border-slate-200 bg-slate-50/60 overflow-hidden">
                  <svg
                    viewBox="0 0 640 245"
                    className="w-full h-auto block"
                    role="img"
                    aria-label="Simple 3-Step Embedded Threat and Fix Flowchart"
                  >
                    <defs>
                      <pattern id="lightGrid" width="24" height="24" patternUnits="userSpaceOnUse">
                        <path d="M 24 0 L 0 0 0 24" fill="none" stroke="#e2e8f0" strokeWidth="0.8" />
                      </pattern>
                    </defs>
                    <rect width="640" height="245" fill="url(#lightGrid)" />

                    {/* Zone Backgrounds */}
                    <rect x="14" y="20" width="188" height="205" rx="10" fill="#fff1f2" fillOpacity="0.45" stroke="#fecdd3" strokeDasharray="4 4" />
                    <text x="26" y="42" className="font-mono" fontSize="9.5" fontWeight="700" fill="#be123c">
                      UNTRUSTED INGRESS
                    </text>

                    <rect x="226" y="20" width="188" height="205" rx="10" fill="#eff6ff" fillOpacity="0.5" stroke="#bfdbfe" strokeDasharray="4 4" />
                    <text x="238" y="42" className="font-mono" fontSize="9.5" fontWeight="700" fill="#1d4ed8">
                      ZONAL GATEWAY ECU
                    </text>

                    <rect x="438" y="20" width="188" height="205" rx="10" fill="#f0fdfa" fillOpacity="0.55" stroke="#99f6e4" strokeDasharray="4 4" />
                    <text x="450" y="42" className="font-mono" fontSize="9.5" fontWeight="700" fill="#0f766e">
                      SAFETY ACTUATOR
                    </text>

                    {/* Straight Clean Flowchart Arrows */}
                    <path
                      id="flow-1-2"
                      d="M 190 132 L 237 132"
                      fill="none"
                      stroke={isAttackMode ? '#ef4444' : '#0d9488'}
                      strokeWidth="3"
                      className="animate-pulse-flow"
                    />
                    <path
                      id="flow-2-3"
                      d="M 403 132 L 450 132"
                      fill="none"
                      stroke={isAttackMode ? '#f59e0b' : '#0d9488'}
                      strokeWidth="3"
                      className="animate-pulse-flow"
                    />

                    {/* Moving Packet Dots */}
                    <circle r="4.5" fill={isAttackMode ? '#ef4444' : '#0d9488'}>
                      <animateMotion dur="1.5s" repeatCount="indefinite">
                        <mpath href="#flow-1-2" />
                      </animateMotion>
                    </circle>
                    <circle r="4.5" fill={isAttackMode ? '#f59e0b' : '#0d9488'}>
                      <animateMotion dur="1.5s" repeatCount="indefinite">
                        <mpath href="#flow-2-3" />
                      </animateMotion>
                    </circle>

                    {/* 3 Clean Flowchart Nodes */}
                    {FLOW_NODES.map((node) => {
                      const isSelected = selectedNodeId === node.id;
                      const strokeColor = !isAttackMode
                        ? '#0d9488'
                        : node.id === 'ota'
                          ? '#ef4444'
                          : node.id === 'ecu'
                            ? '#f59e0b'
                            : '#2563eb';

                      return (
                        <g
                          key={node.id}
                          transform={`translate(${node.x}, ${node.y})`}
                          onClick={() => setSelectedNodeId(node.id)}
                          className="cursor-pointer"
                        >
                          <rect
                            width="166"
                            height="76"
                            rx="10"
                            fill="#ffffff"
                            stroke={isSelected ? '#2563eb' : strokeColor}
                            strokeWidth={isSelected ? '2.5' : '1.5'}
                          />
                          <circle cx="14" cy="20" r="4.5" fill={strokeColor} />
                          <text x="25" y="23" fontSize="9" fontWeight="700" fill="#64748b" className="font-mono">
                            {node.step} · {node.cwe}
                          </text>
                          <text x="12" y="45" fontSize="11.5" fontWeight="700" fill="#0f172a" className="font-display">
                            {node.label}
                          </text>
                          <text x="12" y="62" fontSize="9" fill="#475569" className="font-mono">
                            {node.fn}
                          </text>
                        </g>
                      );
                    })}
                  </svg>
                </div>

                {/* Clear Side-by-Side Error vs ThreatForge Fix Explanation */}
                <div className="mt-4 grid grid-cols-1 md:grid-cols-2 gap-3">
                  <div
                    className={`rounded-xl border p-4 transition-all ${
                      isAttackMode
                        ? 'border-rose-300 bg-rose-50/60'
                        : 'border-slate-200 bg-slate-50/60 opacity-80'
                    }`}
                  >
                    <div className="font-mono text-[11px] font-bold uppercase text-rose-700">
                      Error Detected · {selectedNode.label}
                    </div>
                    <h3 className="mt-1 font-display text-sm font-bold text-slate-900">
                      {selectedNode.errorTitle}
                    </h3>
                    <p className="mt-1 text-xs leading-relaxed text-slate-600">
                      {selectedNode.errorText}
                    </p>
                  </div>

                  <div
                    className={`rounded-xl border p-4 transition-all ${
                      !isAttackMode
                        ? 'border-teal-400 bg-teal-50/70 ring-2 ring-teal-500/15'
                        : 'border-blue-200 bg-blue-50/40'
                    }`}
                  >
                    <div className="font-mono text-[11px] font-bold uppercase text-teal-700">
                      How ThreatForge Fixes It
                    </div>
                    <h3 className="mt-1 font-display text-sm font-bold text-slate-900">
                      {selectedNode.fixTitle}
                    </h3>
                    <p className="mt-1 text-xs leading-relaxed text-slate-600">
                      {selectedNode.fixText}
                    </p>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Interactive 4-Step Pipeline Flow Showcase */}
      <section id="pipeline" className="w-full bg-white border-b border-slate-200 py-14 lg:py-18">
        <div className="w-full px-6 lg:px-12 space-y-8">
          <div className="flex flex-wrap items-end justify-between gap-4">
            <div className="max-w-3xl space-y-2">
              <span className="font-mono text-xs font-semibold uppercase tracking-wider text-blue-600">
                END-TO-END DETERMINISTIC ARCHITECTURE
              </span>
              <h2 className="font-display text-2xl sm:text-3xl font-bold text-slate-900">
                Four Automated Stages from Diagram to Proof
              </h2>
              <p className="text-sm sm:text-base text-slate-600 leading-relaxed">
                Interact with each stage below to trace how {activeScenario.label} ({activeScenario.mcu}) moves from raw engineering files to verified security proofs.
              </p>
            </div>

            <div className="flex items-center gap-2.5">
              <button
                type="button"
                onClick={handleReplayFlow}
                className="inline-flex items-center gap-1.5 rounded-lg bg-blue-600 px-3.5 py-2 font-mono text-xs font-semibold text-white hover:bg-blue-700 cursor-pointer transition-colors"
              >
                <RotateCcw className="h-3.5 w-3.5" />
                Refresh Numbers
              </button>
            </div>
          </div>

          {/* Animated Flow Progress Bar */}
          <div className="w-full h-1.5 rounded-full bg-slate-100 overflow-hidden">
            <div
              className="h-full bg-gradient-to-r from-blue-600 via-teal-500 to-blue-600 transition-all duration-500 rounded-full"
              style={{ width: `${((activeStageIdx + 1) / PIPELINE_STAGES.length) * 100}%` }}
            />
          </div>

          {/* 4-Stage Cards with Interactive Flow Connectors */}
          <div className="grid grid-cols-1 lg:grid-cols-4 gap-5 relative">
            {PIPELINE_STAGES.map((stage, idx) => {
              const Icon = stage.icon;
              const active = activeStageIdx === idx;
              const completed = idx < activeStageIdx;

              return (
                <div key={stage.id} className="relative flex items-stretch">
                  <button
                    type="button"
                    onMouseEnter={() => setActiveStageIdx(idx)}
                    onFocus={() => setActiveStageIdx(idx)}
                    onClick={() => setActiveStageIdx(idx)}
                    className={`w-full rounded-xl border p-5 text-left transition-all cursor-pointer flex flex-col justify-between ${
                      active
                        ? 'border-blue-600 bg-blue-50/50 ring-2 ring-blue-600/15 shadow-md -translate-y-0.5'
                        : completed
                          ? 'border-teal-300 bg-teal-50/20 hover:border-blue-300'
                          : 'border-slate-200 bg-white hover:border-slate-300 hover:bg-slate-50/70'
                    }`}
                  >
                    <div>
                      <div className="flex items-center justify-between">
                        <span
                          className={`font-mono text-xs font-bold ${
                            active ? 'text-blue-700' : completed ? 'text-teal-700' : 'text-slate-500'
                          }`}
                        >
                          STEP {stage.step}
                        </span>
                        <div
                          className={`flex h-9 w-9 items-center justify-center rounded-lg transition-colors ${
                            active
                              ? 'bg-blue-600 text-white'
                              : completed
                                ? 'bg-teal-600 text-white'
                                : 'bg-slate-100 text-slate-700'
                          }`}
                        >
                          <Icon className="h-4 w-4" />
                        </div>
                      </div>
                      <h3 className="mt-4 font-display text-base font-bold text-slate-900">
                        {stage.title}
                      </h3>
                      <div className="mt-0.5 font-mono text-[11px] text-slate-500">
                        {stage.subtitle}
                      </div>
                      <p className="mt-2.5 text-xs leading-relaxed text-slate-600">
                        {stage.description}
                      </p>
                    </div>

                    <div className="mt-4 pt-3 border-t border-slate-200/80 flex items-center justify-between font-mono text-xs">
                      <span className="text-slate-500">{stage.metricLabel}</span>
                      <span className={`font-bold ${active ? 'text-blue-700' : 'text-slate-900'}`}>
                        <AnimatedNumber
                          value={stage.metricValue}
                          decimals={stage.metricDecimals || 0}
                          suffix={stage.metricSuffix}
                          refreshKey={refreshKey}
                        />
                      </span>
                    </div>
                  </button>

                  {idx < PIPELINE_STAGES.length - 1 && (
                    <div
                      className="hidden lg:flex absolute -right-4 top-1/2 -translate-y-1/2 z-10 h-7 w-7 items-center justify-center rounded-full border border-slate-200 bg-white shadow-xs"
                      aria-hidden="true"
                    >
                      <ArrowRight
                        className={`h-3.5 w-3.5 transition-colors ${
                          idx < activeStageIdx ? 'text-teal-600' : 'text-blue-600'
                        }`}
                      />
                    </div>
                  )}
                </div>
              );
            })}
          </div>

          {/* Interactive Stage Workbench + Realistic Hardware Image */}
          <div className="editorial-card rounded-2xl overflow-hidden grid grid-cols-1 lg:grid-cols-12">
            <div className="lg:col-span-7 flex flex-col">
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 bg-slate-50 px-6 py-3.5">
                <div className="flex items-center gap-2 font-mono text-xs font-semibold text-slate-800">
                  <Activity className="h-4 w-4 text-blue-600" />
                  STAGE {activeStage.step}: {activeStage.title.toUpperCase()} — INTERACTIVE WORKBENCH
                </div>
                <span className="font-mono text-[11px] font-semibold text-teal-700 bg-teal-50 border border-teal-200 rounded px-2 py-0.5">
                  {activeScenario.mcu}
                </span>
              </div>

              <div className="flex-1 p-6 bg-white space-y-4">
                {activeStage.id === 'parser' && (
                  <div className="space-y-3">
                    <p className="text-xs text-slate-600">
                      Extracted AUTOSAR Software Components &amp; Trust Zones for <strong>{activeScenario.label}</strong>:
                    </p>
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                      {activeScenario.nodes.map((n) => (
                        <div key={n.id} className="rounded-lg border border-slate-200 bg-slate-50 p-3 flex items-center justify-between">
                          <div>
                            <div className="font-display text-xs font-bold text-slate-900">{n.label}</div>
                            <div className="font-mono text-[10px] text-slate-500">{n.sublabel}</div>
                          </div>
                          <span className="font-mono text-[10px] font-semibold text-blue-700 bg-blue-50 border border-blue-200 rounded px-2 py-0.5">
                            {n.cwe}
                          </span>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {activeStage.id === 'hungarian' && (
                  <div className="space-y-3">
                    <p className="text-xs text-slate-600">
                      Click any bipartite assignment pair to inspect its Hungarian confidence score:
                    </p>
                    <div className="space-y-2">
                      {HUNGARIAN_DEMO_PAIRS.map((pair, pIdx) => (
                        <button
                          key={pair.swc}
                          type="button"
                          onClick={() => setSelectedPairIdx(pIdx)}
                          className={`w-full rounded-lg border px-4 py-2.5 flex items-center justify-between text-left font-mono text-xs cursor-pointer transition-colors ${
                            selectedPairIdx === pIdx
                              ? 'border-blue-600 bg-blue-50/70 text-slate-900'
                              : 'border-slate-200 bg-slate-50 text-slate-700 hover:bg-slate-100/70'
                          }`}
                        >
                          <span className="font-semibold">{pair.swc}</span>
                          <span className="text-blue-600">↔</span>
                          <span className="text-teal-700 font-semibold">{pair.fn}</span>
                          <span className="rounded bg-white border border-slate-200 px-2 py-0.5 font-bold text-blue-700">
                            {pair.score}%
                          </span>
                        </button>
                      ))}
                    </div>
                  </div>
                )}

                {activeStage.id === 'stride' && (
                  <div className="space-y-3">
                    <div className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-2.5 font-mono text-xs font-bold text-rose-800">
                      ROOT GOAL [OR]: Compromise {activeScenario.label} via {selectedNode.label}
                    </div>
                    <div className="pl-4 border-l-2 border-slate-200 space-y-2.5">
                      <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs">
                        <div className="font-mono font-bold text-blue-700">
                          [AND] Step 1: Reach {selectedNode.fn} ({selectedNode.cwe})
                        </div>
                        <p className="mt-1 text-slate-600">{selectedNode.errorText}</p>
                      </div>
                      <div className="rounded-lg border border-teal-200 bg-teal-50/70 p-3 text-xs flex items-start gap-2">
                        <ShieldCheck className="h-4 w-4 text-teal-700 shrink-0 mt-0.5" />
                        <div>
                          <strong className="text-teal-900">Countermeasure:</strong>{' '}
                          <span className="text-teal-800">{selectedNode.fixText}</span>
                        </div>
                      </div>
                    </div>
                  </div>
                )}

                {activeStage.id === 'validation' && (
                  <div className="space-y-3">
                    <div className="flex items-center justify-between gap-2">
                      <span className="inline-flex items-center gap-1.5 font-mono text-xs font-bold text-slate-800">
                        <Terminal className="h-4 w-4 text-blue-600" />
                        HIL / QEMU Virtual CAN-FD Console
                      </span>
                      <div className="inline-flex rounded-lg border border-slate-200 bg-slate-50 p-0.5">
                        <button
                          type="button"
                          onClick={() => setHilPatched(false)}
                          className={`rounded-md px-2.5 py-1 font-mono text-[11px] font-semibold cursor-pointer ${
                            !hilPatched ? 'bg-rose-600 text-white' : 'text-slate-600'
                          }`}
                        >
                          Exploit Active
                        </button>
                        <button
                          type="button"
                          onClick={() => setHilPatched(true)}
                          className={`rounded-md px-2.5 py-1 font-mono text-[11px] font-semibold cursor-pointer ${
                            hilPatched ? 'bg-teal-600 text-white' : 'text-slate-600'
                          }`}
                        >
                          Apply Patch &amp; Re-Test
                        </button>
                      </div>
                    </div>
                    <pre className="rounded-xl bg-slate-900 p-4 font-mono text-xs leading-relaxed text-slate-100 overflow-x-auto">
                      {hilPatched
                        ? `[SIM] Target: ${activeScenario.mcu} (Patched Build)\n[TEST] Re-running ${selectedNode.fn} fault-injection vector...\n[CHECK] Bounds & signature verification enforced.\n[PASS] Exploit blocked — Status: MITIGATED (0ms regression)`
                        : `[SIM] Target: ${activeScenario.mcu} (Baseline Build)\n[TEST] Injecting ${selectedNode.cwe} payload into ${selectedNode.fn}...\n[WARN] Trust boundary crossed from ${selectedNode.sublabel}.\n[VULN] Exploit reproduced! Click "Apply Patch & Re-Test" to verify fix.`}
                    </pre>
                  </div>
                )}
              </div>
            </div>

            <div className="lg:col-span-5 border-t lg:border-t-0 lg:border-l border-slate-200 bg-slate-50/70 p-5 flex flex-col justify-between gap-3">
              <div className="overflow-hidden rounded-xl border border-slate-200 bg-white">
                <img
                  src={activeStage.image}
                  alt={activeStage.imageCaption}
                  className="w-full h-56 object-cover transition-transform duration-500 hover:scale-105"
                />
              </div>
              <div className="flex items-center justify-between gap-2">
                <span className="font-mono text-xs font-semibold text-slate-700">
                  {activeStage.imageCaption}
                </span>
                <Link
                  to="/app"
                  className="shrink-0 font-mono text-xs font-bold text-blue-600 hover:text-blue-700 inline-flex items-center gap-1"
                >
                  Open Workspace <ChevronRight className="h-3.5 w-3.5" />
                </Link>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Realistic Hardware & Testbed Showcase */}
      <section id="capabilities" className="w-full bg-slate-50 py-14 lg:py-18">
        <div className="w-full px-6 lg:px-12 space-y-10">
          <div className="flex flex-wrap items-end justify-between gap-4">
            <div className="max-w-2xl space-y-2">
              <span className="font-mono text-xs font-semibold uppercase tracking-wider text-teal-700">
                ENGINEERED FOR REAL EMBEDDED TARGETS
              </span>
              <h2 className="font-display text-2xl sm:text-3xl font-bold text-slate-900">
                Built for Automotive, Industrial &amp; IoT Security Teams
              </h2>
            </div>
            <Link
              to="/app"
              className="inline-flex items-center gap-2 rounded-lg bg-slate-900 px-5 py-3 font-mono text-xs font-semibold text-white hover:bg-slate-800 transition-colors"
            >
              Open Full Analysis Suite
              <ArrowRight className="h-4 w-4" />
            </Link>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            {SHOWCASE_VISUALS.map((card) => (
              <div key={card.title} className="editorial-card rounded-2xl overflow-hidden flex flex-col">
                <div className="h-52 w-full overflow-hidden border-b border-slate-200 bg-white">
                  <img
                    src={card.image}
                    alt={card.title}
                    className="h-full w-full object-cover transition-transform duration-500 hover:scale-105"
                  />
                </div>
                <div className="p-5 space-y-2 flex-1">
                  <span className="inline-block rounded border border-blue-200 bg-blue-50 px-2 py-0.5 font-mono text-[10px] font-bold text-blue-700">
                    {card.tag}
                  </span>
                  <h3 className="font-display text-base font-bold text-slate-900">{card.title}</h3>
                  <p className="text-xs leading-relaxed text-slate-600">{card.caption}</p>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Full-width Editorial Footer */}
      <footer className="mt-auto w-full border-t border-slate-200 bg-white px-6 lg:px-12 py-8">
        <div className="w-full flex flex-col sm:flex-row items-center justify-between gap-4 text-xs text-slate-500">
          <div className="flex items-center gap-2.5">
            <ShieldAlert className="h-4 w-4 text-blue-600" />
            <span className="font-display font-bold text-slate-900">ThreatForge AI</span>
            <span className="font-mono text-slate-400">·</span>
            <span>Embedded Systems Threat Modeling &amp; Security Validation</span>
          </div>
          <div className="flex items-center gap-6 font-mono">
            <Link to="/app" className="hover:text-blue-600 transition-colors">
              Workspace
            </Link>
            <Link to="/app/matching" className="hover:text-blue-600 transition-colors">
              Hungarian Matrix
            </Link>
            <Link to="/app/stride" className="hover:text-blue-600 transition-colors">
              STRIDE Trees
            </Link>
            <Link to="/app/export" className="hover:text-blue-600 transition-colors">
              Compliance Export
            </Link>
          </div>
        </div>
      </footer>
    </div>
  );
}
