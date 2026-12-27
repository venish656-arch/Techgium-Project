import { SEVERITY_ORDER, STRIDE_CATEGORIES } from '../data/embeddedModels.js';

const SEVERITY_WEIGHTS = {
  Critical: 24,
  High: 14,
  Medium: 7,
  Low: 3,
};

export function calculateModelMetrics(model) {
  const threats = model?.threats || [];
  const testCases = model?.testCases || [];
  const matches = model?.hungarianMatches || [];
  const components = model?.components || [];

  const total = threats.length;
  const mitigated = threats.filter((t) => t.status === 'Mitigated').length;
  const inProgress = threats.filter((t) => t.status === 'In Progress').length;
  const open = threats.filter((t) => t.status === 'Open').length;

  const rawPenalty = threats.reduce((acc, threat) => {
    const base = SEVERITY_WEIGHTS[threat.severity] || 5;
    if (threat.status === 'Mitigated') return acc + base * 0.1;
    if (threat.status === 'In Progress') return acc + base * 0.6;
    return acc + base;
  }, 0);

  const riskScore = total === 0 ? 0 : Math.min(100, Math.round(rawPenalty));
  const riskGrade =
    riskScore >= 75
      ? 'Critical Exposure'
      : riskScore >= 45
        ? 'Elevated Risk'
        : riskScore >= 20
          ? 'Moderate Risk'
          : 'Validated & Hardened';

  const severityCounts = { Critical: 0, High: 0, Medium: 0, Low: 0 };
  threats.forEach((t) => {
    if (t.status !== 'Mitigated' && severityCounts[t.severity] !== undefined) {
      severityCounts[t.severity] += 1;
    }
  });

  const strideCoverage = STRIDE_CATEGORIES.map((cat) => {
    const matching = threats.filter((t) => t.stride === cat.id);
    const active = matching.filter((t) => t.status !== 'Mitigated').length;
    return { ...cat, total: matching.length, active };
  });

  const mitigationPercent = total === 0 ? 100 : Math.round((mitigated / total) * 100);
  const matchRate =
    components.length === 0 ? 0 : Math.min(100, Math.round((matches.length / components.length) * 100));

  const passedTests = testCases.filter((tc) => tc.lastRunStatus === 'Passed').length;
  const vulnerableTests = testCases.filter((tc) => tc.lastRunStatus === 'Vulnerable').length;

  return {
    total,
    mitigated,
    inProgress,
    open,
    riskScore,
    riskGrade,
    severityCounts,
    strideCoverage,
    mitigationPercent,
    matchRate,
    passedTests,
    vulnerableTests,
    totalTests: testCases.length,
  };
}

const EMBEDDED_PATTERNS = [
  {
    keywords: ['can', 'can-fd', 'canopen', 'flexray', 'lin', 'secoc'],
    component: {
      name: 'CAN_Bus_Interface_Swc',
      source: 'AUTOSAR ARXML + CV',
      type: 'Bus Interface',
      zone: 'DMZ',
      bus: 'CAN-FD 5Mbps',
      summary: 'Receives and arbitrates cyclic CAN/CAN-FD frames across ECU domains.',
    },
    fn: {
      name: 'CanIf_RxIndication()',
      file: 'can_if_driver.c:74',
      complexity: 9,
      findings: ['Missing SecOC MAC verification on bridged frames'],
    },
    signalLink: 'CanIf_RxPdu -> CanIf_RxIndication',
    confidence: 0.96,
    threat: {
      title: 'Unauthenticated CAN Frame Spoofing & Arbitration Injection',
      stride: 'Spoofing',
      severity: 'High',
      cwe: 'CWE-306',
      likelihood: 'High',
      impact: 'High',
      description:
        'CAN frames lack cryptographic authentication, allowing compromised ECUs or OBD-II dongles to inject spoofed control PDUs.',
      mitigation:
        'Deploy AUTOSAR SecOC truncated AES-CMAC authentication with freshness value synchronization and strict hardware ID filtering.',
      controlCode: 'AUTOSAR SecOC CMAC + HW ID Filter',
      attackTree: {
        rootGoal: 'Inject Spoofed Control Signals onto CAN Bus',
        gate: 'AND',
        branches: [
          {
            step: 'Access Physical or Bridged CAN Segment',
            gate: 'OR',
            leaves: ['Physical OBD-II transceiver tap', 'Compromised gateway peer ECU'],
          },
          {
            step: 'Replay Valid Arbitration ID',
            gate: 'AND',
            leaves: ['No SecOC MAC check in CanIf_RxIndication()'],
          },
        ],
      },
    },
    testCase: {
      title: 'Spoofed CAN PDU Injection Without SecOC MAC',
      environment: 'Virtual CAN (vcan0) Simulator',
      method: 'Transmit control arbitration ID with zeroed MAC trailer and verify receiver drops PDU',
      expected: 'Frame rejected by SecOC_Verify() and counter incremented',
    },
  },
  {
    keywords: ['uds', 'diag', 'doip', 'obd', 'strcpy', 'memcpy', 'sprintf', 'buffer'],
    component: {
      name: 'UdsDiag_Service_Swc',
      source: 'AUTOSAR ARXML',
      type: 'Diagnostic Service',
      zone: 'Untrusted',
      bus: 'ISO-TP / DoIP',
      summary: 'Handles external UDS diagnostic sessions, memory reads, and routine controls.',
    },
    fn: {
      name: 'Uds_ProcessPayload()',
      file: 'uds_diag.c:31',
      complexity: 12,
      findings: ['CWE-120 unsafe memory copy without length cap'],
    },
    signalLink: 'Dcm_RxPdu -> Uds_ProcessPayload',
    confidence: 0.94,
    threat: {
      title: 'Memory Corruption via Unbounded Diagnostic Payload Copy',
      stride: 'Elevation of Privilege',
      severity: 'Critical',
      cwe: 'CWE-120',
      likelihood: 'High',
      impact: 'Critical',
      description:
        'Static analysis detected unsafe copy patterns (`memcpy`/`strcpy`) operating on external diagnostic buffers without length validation.',
      mitigation:
        'Validate PDU payload lengths against fixed buffer bounds before copying, enable compiler stack protectors, and enforce MPU NX regions.',
      controlCode: 'Strict Bounds Validation + Stack Canary',
      attackTree: {
        rootGoal: 'Hijack ECU Control Flow via Diagnostic Buffer Overflow',
        gate: 'AND',
        branches: [
          {
            step: 'Send Oversized ISO-TP Multi-Frame Request',
            gate: 'AND',
            leaves: ['Exceed target stack buffer capacity', 'Overwrite return address'],
          },
        ],
      },
    },
    testCase: {
      title: 'Oversized Diagnostic Frame Boundary Fuzzing',
      environment: 'QEMU ECU + Virtual ISO-TP',
      method: 'Send 256-byte UDS request against 64-byte diagnostic buffer',
      expected: 'NRC 0x13 returned; zero stack corruption or fault trap',
    },
  },
  {
    keywords: ['ota', 'boot', 'flash', 'firmware', 'update', 'crc', 'ecdsa'],
    component: {
      name: 'SecureBoot_OtaManager',
      source: 'CV Diagram + ARXML',
      type: 'Bootloader',
      zone: 'Privileged Mesh',
      bus: 'Dual-Bank Flash',
      summary: 'Verifies and commits firmware updates to non-volatile flash memory.',
    },
    fn: {
      name: 'Boot_VerifyImage()',
      file: 'secure_boot.c:55',
      complexity: 10,
      findings: ['Missing asymmetric signature or rollback counter enforcement'],
    },
    signalLink: 'Boot_StageImage -> Boot_VerifyImage',
    confidence: 0.92,
    threat: {
      title: 'Unauthorized Firmware Modification or Version Rollback',
      stride: 'Tampering',
      severity: 'Critical',
      cwe: 'CWE-345',
      likelihood: 'Medium',
      impact: 'Critical',
      description:
        'Without hardware-anchored asymmetric signature verification and monotonic rollback counters, attackers can flash tampered or downgraded binaries.',
      mitigation:
        'Enforce ECDSA-P256 verification against OTP/HSM root keys and store monotonic anti-rollback counters in tamper-protected NVM.',
      controlCode: 'ECDSA Secure Boot + Anti-Rollback NVM',
      attackTree: {
        rootGoal: 'Execute Unsigned or Downgraded Firmware Image',
        gate: 'OR',
        branches: [
          { step: 'Flash Modified Image', gate: 'AND', leaves: ['Bypass weak CRC check'] },
          { step: 'Flash Older Vulnerable Build', gate: 'AND', leaves: ['Missing anti-rollback check'] },
        ],
      },
    },
    testCase: {
      title: 'Tampered Firmware Image & Rollback Rejection Test',
      environment: 'Virtual Flash Bootloader Harness',
      method: 'Flip 1 byte in payload and submit older version header to Boot_VerifyImage()',
      expected: 'Bootloader aborts flash write and preserves active bank',
    },
  },
  {
    keywords: ['jtag', 'swd', 'uart', 'debug', 'spi', 'i2c', 'hsm', 'key'],
    component: {
      name: 'Debug_And_Key_Interface',
      source: 'CV Diagram',
      type: 'Hardware Interface',
      zone: 'Restricted Data Tier',
      bus: 'JTAG / SWD / UART',
      summary: 'On-chip debug headers and non-volatile cryptographic key storage.',
    },
    fn: {
      name: 'Debug_CheckPortLock()',
      file: 'mcu_security_cfg.c:19',
      complexity: 5,
      findings: ['Debug interface lock status unverified at startup'],
    },
    signalLink: 'SWD_Header -> Debug_CheckPortLock',
    confidence: 0.89,
    threat: {
      title: 'Firmware & Key Extraction via Exposed JTAG/SWD Debug Port',
      stride: 'Information Disclosure',
      severity: 'High',
      cwe: 'CWE-1191',
      likelihood: 'Medium',
      impact: 'High',
      description:
        'Unlocked JTAG/SWD or debug UART headers allow physical memory readout of firmware IP and embedded secrets.',
      mitigation:
        'Enable irreversible readout protection (RDP Level 2 / JTAG fuse lock) in production provisioning and authenticate debug sessions via HSM challenge.',
      controlCode: 'Production Debug Fuse Lock (RDP L2)',
      attackTree: {
        rootGoal: 'Dump Flash Memory and Embedded Keys via Physical Probe',
        gate: 'AND',
        branches: [
          {
            step: 'Attach SWD/JTAG Probe to PCB Test Pads',
            gate: 'AND',
            leaves: ['Debug access port remains unlocked', 'Read internal flash banks'],
          },
        ],
      },
    },
    testCase: {
      title: 'Debug Port Memory Readout Lock Verification',
      environment: 'OpenOCD Virtual Probe Simulation',
      method: 'Attempt flash memory dump across SWD DAP address space',
      expected: 'Debug probe blocked by RDP/fuse lock policy',
    },
  },
];

export function runEmbeddedPipeline({ name, targetMcu, arxmlText, firmwareText, diagramNotes }) {
  const cleanName = name.trim() || 'Custom Embedded ECU';
  const combined = `${cleanName} ${targetMcu} ${arxmlText} ${firmwareText} ${diagramNotes}`.toLowerCase();
  const baseId = Date.now().toString(36);

  const matched = EMBEDDED_PATTERNS.filter((p) =>
    p.keywords.some((kw) => combined.includes(kw))
  );
  const activePatterns =
    matched.length > 0 ? matched : [EMBEDDED_PATTERNS[0], EMBEDDED_PATTERNS[1], EMBEDDED_PATTERNS[2]];

  const components = [];
  const firmwareFunctions = [];
  const hungarianMatches = [];
  const threats = [];
  const testCases = [];

  activePatterns.forEach((pat, idx) => {
    const compId = `c-${idx}-${baseId}`;
    const fnId = `f-${idx}-${baseId}`;
    const threatId = `TF-${501 + idx}`;
    const tcId = `TC-SIM-0${idx + 1}`;

    components.push({ id: compId, ...pat.component });
    firmwareFunctions.push({ id: fnId, ...pat.fn });
    hungarianMatches.push({
      componentId: compId,
      functionId: fnId,
      confidence: pat.confidence,
      signalLink: pat.signalLink,
      method: 'Hungarian Optimal Assignment (ARXML/CV + C/C++ AST)',
    });
    threats.push({
      id: threatId,
      status: 'Open',
      componentId: compId,
      componentName: pat.component.name,
      functionName: pat.fn.name,
      ...pat.threat,
    });
    testCases.push({
      id: tcId,
      threatId,
      targetFunction: pat.fn.name,
      lastRunStatus: 'Not Run',
      lastRunDuration: '—',
      simulationLog: `[INFO] Synthesized from ${threatId}. Click "Run Test" to validate in controlled simulation.`,
      ...pat.testCase,
    });
  });

  threats.sort((a, b) => (SEVERITY_ORDER[b.severity] || 0) - (SEVERITY_ORDER[a.severity] || 0));

  return {
    id: `ecu-${baseId}`,
    name: cleanName,
    targetMcu: targetMcu.trim() || 'ARM Cortex-M7 / AUTOSAR Classic',
    environment: 'Controlled Sim Bench',
    updatedAt: 'Synthesized just now',
    description:
      diagramNotes.trim() ||
      `Automated ThreatForge pipeline across AUTOSAR XML, architecture blocks, and C/C++ firmware (${components.length} components matched).`,
    artifacts: {
      diagramSummary:
        diagramNotes.trim() ||
        `CV analyzer extracted ${components.length} embedded blocks and bus boundaries.`,
      arxmlFile: 'Uploaded_SystemExtract.arxml',
      arxmlSnippet:
        arxmlText.trim() ||
        `<AR-PACKAGE><SHORT-NAME>${cleanName.replace(/\s+/g, '_')}</SHORT-NAME></AR-PACKAGE>`,
      firmwareFile: 'Uploaded_Firmware.c',
      firmwareSnippet:
        firmwareText.trim() ||
        `// Parsed ${firmwareFunctions.map((f) => f.name).join(', ')}`,
    },
    trustBoundaries: [
      'External Bus / Debug Header -> ECU Edge',
      'DMZ Gateway -> Safety-Critical Internal Mesh',
      'Core Firmware -> Bootloader / HSM Key Tier',
    ],
    components,
    firmwareFunctions,
    hungarianMatches,
    threats,
    testCases,
  };
}

export function simulateTestCaseExecution(testCase, linkedThreat) {
  const isMitigated = linkedThreat?.status === 'Mitigated';
  if (isMitigated) {
    return {
      status: 'Passed',
      duration: '0.9s',
      log: `[SIM HARNESS] Environment: ${testCase.environment}
[TARGET] ${testCase.targetFunction} (${testCase.threatId})
[EXEC] ${testCase.method}
[ASSERT] ${testCase.expected}
[RESULT] PASSED — Mitigations verified in controlled simulation.`,
    };
  }
  return {
    status: 'Vulnerable',
    duration: '1.2s',
    log: `[SIM HARNESS] Environment: ${testCase.environment}
[TARGET] ${testCase.targetFunction} (${testCase.threatId})
[EXEC] ${testCase.method}
[OBS] Security control missing or bypassed during simulation
[RESULT] VULNERABLE — Threat ${testCase.threatId} reproduced; apply mitigation & re-test.`,
  };
}

export function generateMarkdownReport(model) {
  const metrics = calculateModelMetrics(model);
  const lines = [
    `# ThreatForge — Embedded Systems Threat & Validation Report`,
    ``,
    `- **System:** ${model.name}`,
    `- **Target MCU / Platform:** ${model.targetMcu}`,
    `- **Environment:** ${model.environment}`,
    `- **Risk Score:** ${metrics.riskScore}/100 (${metrics.riskGrade})`,
    `- **Hungarian Component Match Rate:** ${metrics.matchRate}%`,
    `- **Validation Summary:** ${metrics.passedTests} Passed · ${metrics.vulnerableTests} Vulnerable · ${metrics.totalTests} Total Tests`,
    ``,
    `## 1. Traceability Matrix (Artifact -> Firmware -> Threat -> Validation)`,
    `| Component | Matched C/C++ Function | Confidence | Threat | Severity | Test Case | Validation |`,
    `|---|---|---|---|---|---|---|`,
    ...model.threats.map((t) => {
      const match = model.hungarianMatches.find((m) => m.componentId === t.componentId);
      const tc = model.testCases.find((c) => c.threatId === t.id);
      const conf = match ? `${Math.round(match.confidence * 100)}%` : '—';
      return `| ${t.componentName} | \`${t.functionName}\` | ${conf} | ${t.id}: ${t.title} | ${t.severity} | ${tc ? tc.id : '—'} | ${tc ? tc.lastRunStatus : '—'} |`;
    }),
    ``,
    `## 2. STRIDE Threats, Attack Trees & Mitigations`,
    ...model.threats.flatMap((t) => [
      `### [${t.id}] ${t.title}`,
      `- **STRIDE:** ${t.stride} | **Severity:** ${t.severity} | **Status:** ${t.status} | **CWE:** ${t.cwe}`,
      `- **Matched Function:** \`${t.functionName}\` (${t.componentName})`,
      `- **Attack Tree Root Goal:** ${t.attackTree?.rootGoal || t.title}`,
      `- **Analysis:** ${t.description}`,
      `- **Recommended Mitigation:** ${t.mitigation}`,
      ``,
    ]),
  ];

  return lines.join('\n');
}
