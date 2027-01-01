import { STRIDE_CATEGORIES } from '../data/mockProject.js';

export function classifyRiskSeverity(riskScore) {
  const score = Number(riskScore) || 0;
  if (score >= 17) return 'Critical';
  if (score >= 10) return 'High';
  if (score >= 5) return 'Medium';
  return 'Low';
}

export function getMatchingStatus(similarity) {
  const pct = (Number(similarity) || 0) * 100;
  if (pct >= 75) return 'MATCHED';
  if (pct >= 50) return 'REVIEW';
  return 'UNMATCHED';
}

export function calculateProjectMetrics(project) {
  const components = project?.architecture?.components || [];
  const interfaces = project?.architecture?.interfaces || [];
  const functions = project?.plan?.functions || [];
  const mappings = project?.plan?.mappings || [];
  const threats = project?.plan?.threats || [];
  const cases = project?.plan?.cases || [];
  const results = project?.validation?.results || [];

  const matchedCount = mappings.filter((m) => m.status === 'MATCHED').length;
  const reviewCount = mappings.filter((m) => m.status === 'REVIEW').length;
  const unmatchedCount = mappings.filter((m) => m.status === 'UNMATCHED').length;

  // Risk calculation: use backend-provided risk_score if present, else likelihood * impact (max 25)
  const normalizedThreats = threats.map((t) => {
    const likelihood = Number(t.likelihood) || 1;
    const impact = Number(t.impact) || 1;
    const risk_score = t.risk_score !== undefined ? Number(t.risk_score) : likelihood * impact;
    const severity = t.severity || classifyRiskSeverity(risk_score);
    return { ...t, likelihood, impact, risk_score, severity };
  });

  const maxRiskScore = normalizedThreats.reduce(
    (max, t) => (t.status !== 'Mitigated' && t.risk_score > max ? t.risk_score : max),
    0
  );
  const avgRiskScore =
    normalizedThreats.length === 0
      ? 0
      : Number(
          (
            normalizedThreats.reduce((sum, t) => sum + t.risk_score, 0) /
            normalizedThreats.length
          ).toFixed(1)
        );

  const severityCounts = { Critical: 0, High: 0, Medium: 0, Low: 0 };
  normalizedThreats.forEach((t) => {
    if (severityCounts[t.severity] !== undefined) {
      severityCounts[t.severity] += 1;
    }
  });

  const strideCoverage = STRIDE_CATEGORIES.map((cat) => {
    const matching = normalizedThreats.filter((t) => t.stride === cat.id);
    const active = matching.filter((t) => t.status !== 'Mitigated').length;
    return { ...cat, total: matching.length, active };
  });

  const passCount = results.filter((r) => r.verdict === 'PASS').length;
  const failCount = results.filter((r) => r.verdict === 'FAIL').length;
  const errorCount = results.filter((r) => r.verdict === 'ERROR').length;
  const untestedCount = normalizedThreats.filter((t) => !t.has_validation_case).length;

  const matchRate =
    interfaces.length === 0
      ? 0
      : Math.round((matchedCount / interfaces.length) * 100);

  return {
    totalComponents: components.length,
    totalInterfaces: interfaces.length,
    parsedFunctions: functions.length,
    matchedInterfaces: matchedCount,
    reviewInterfaces: reviewCount,
    unmatchedInterfaces: unmatchedCount,
    matchRate,
    totalThreats: normalizedThreats.length,
    maxRiskScore,
    avgRiskScore,
    riskGrade: classifyRiskSeverity(maxRiskScore || 1),
    severityCounts,
    strideCoverage,
    totalCases: cases.length,
    passCount,
    failCount,
    errorCount,
    untestedCount,
  };
}

/**
 * Mock T2 Extractor: produces an editable Architecture object from uploaded files.
 */
export function mockExtractArchitecture({ name, targetMcu, description, architectureFile, sourceFiles }) {
  const id = `proj-${Date.now()}`;
  const archName = architectureFile?.name || 'System_Architecture.arxml';
  const baseComponents = [
    {
      id: 'comp-ext-ingress',
      name: 'External_Comm_Ingress',
      type: 'External Interface',
      zone: 'Untrusted',
      summary: `Extracted from ${archName}: external diagnostic and telemetry ingress.`,
    },
    {
      id: 'comp-main-ecu',
      name: `${name.replace(/\s+/g, '_')}_Core`,
      type: 'AUTOSAR SWC',
      zone: 'DMZ',
      summary: `Primary controller parsed from ${archName} targeting ${targetMcu || 'Embedded MCU'}.`,
    },
    {
      id: 'comp-ota-boot',
      name: 'SecureBoot_OtaManager',
      type: 'Bootloader',
      zone: 'Privileged Mesh',
      summary: 'Manages firmware staging and flash verification.',
    },
    {
      id: 'comp-safety-actuator',
      name: 'Safety_Actuator_Core',
      type: 'Safety MCU',
      zone: 'Restricted Data Tier',
      summary: 'Safety-critical actuation control loop.',
    },
  ];

  const baseInterfaces = [
    {
      id: 'if-ingress-core',
      name: 'Diag_Command_Rx',
      source_id: 'comp-ext-ingress',
      target_id: 'comp-main-ecu',
      protocol: 'CAN-FD / DoIP',
      direction: 'BIDIRECTIONAL',
      data_type: 'DiagFrame_t',
      fields: 'service_id, length, payload[]',
      confidence: 0.91,
      warnings: [],
    },
    {
      id: 'if-core-ota',
      name: 'Ota_Image_Verify',
      source_id: 'comp-main-ecu',
      target_id: 'comp-ota-boot',
      protocol: 'Internal RTE',
      direction: 'UNIDIRECTIONAL',
      data_type: 'OtaHeader_t',
      fields: 'magic, size, crc32, signature',
      confidence: 0.86,
      warnings: [],
    },
    {
      id: 'if-core-safety',
      name: 'Actuator_Torque_Cmd',
      source_id: 'comp-main-ecu',
      target_id: 'comp-safety-actuator',
      protocol: 'SPI / Internal Bus',
      direction: 'UNIDIRECTIONAL',
      data_type: 'TorqueCmd_t',
      fields: 'torque_nm, crc, counter',
      confidence: 0.69,
      warnings: ['Verify SPI frame checksum field in source code'],
    },
  ];

  return {
    version: '1.0',
    project_id: id,
    name: name.trim(),
    target_mcu: targetMcu.trim() || 'AUTOSAR Classic / Embedded C++',
    description:
      description?.trim() ||
      `Extracted from ${archName} with ${sourceFiles.length} firmware source file(s).`,
    revision: 1,
    stage: 'REVIEW',
    architecture_confirmed: false,
    modes: { t2: 'mock', t3: 'mock', t4: 'mock' },
    uploaded_files: {
      architecture: architectureFile
        ? { name: architectureFile.name, size: architectureFile.size }
        : null,
      sources: sourceFiles.map((f) => ({ name: f.name, size: f.size })),
    },
    architecture: {
      warnings: [
        `Mock T2 extracted ${baseComponents.length} components and ${baseInterfaces.length} interfaces from ${archName}. Review and edit before running analysis.`,
      ],
      components: baseComponents,
      interfaces: baseInterfaces,
    },
    plan: null,
    validation: null,
  };
}

/**
 * Mock T3 Analyzer: maps confirmed architecture interfaces to source functions & STRIDE threats.
 */
export function mockAnalyzeProject(project) {
  const interfaces = project.architecture?.interfaces || [];
  const sourceFiles = project.uploaded_files?.sources || [];
  const defaultFile = sourceFiles[0]?.name || 'firmware_main.c';

  const functions = interfaces.slice(0, Math.max(1, interfaces.length - 1)).map((iface, idx) => ({
    id: `fn-${idx + 1}`,
    name: `${iface.name.replace(/[^a-zA-Z0-9]/g, '_')}_Handler`,
    filename: sourceFiles[idx % Math.max(1, sourceFiles.length)]?.name || defaultFile,
    line_number: 24 + idx * 35,
    findings: [idx === 0 ? 'Unchecked input length' : 'Missing freshness/integrity check'],
  }));

  const mappings = interfaces.map((iface, idx) => {
    const fn = functions[idx] || null;
    const similarity = fn ? (idx === 0 ? 0.92 : idx === 1 ? 0.81 : 0.64) : 0.22;
    const status = fn ? getMatchingStatus(similarity) : 'UNMATCHED';
    return {
      interface_id: iface.id,
      function_id: fn ? fn.id : null,
      similarity,
      status,
    };
  });

  const threats = interfaces.map((iface, idx) => {
    const map = mappings[idx];
    const fn = functions.find((f) => f.id === map.function_id);
    const likelihood = idx === 0 ? 5 : idx === 1 ? 4 : 2;
    const impact = idx === 0 ? 4 : idx === 1 ? 4 : 3;
    const risk_score = likelihood * impact;
    const hasCase = Boolean(fn);

    return {
      id: `TH-0${idx + 1}`,
      interface_id: iface.id,
      component_id: iface.target_id,
      function_id: fn ? fn.id : null,
      stride: idx === 0 ? 'Elevation of Privilege' : idx === 1 ? 'Tampering' : 'Repudiation',
      title: `${iface.name}: ${idx === 0 ? 'Buffer Bounds Violation' : idx === 1 ? 'Unverified Payload Integrity' : 'Unmatched Interface Review'}`,
      cwe: idx === 0 ? 'CWE-120' : idx === 1 ? 'CWE-345' : 'CWE-778',
      likelihood,
      impact,
      risk_score,
      severity: classifyRiskSeverity(risk_score),
      status: 'Open',
      has_validation_case: hasCase,
      description: `Design review item for ${iface.name} (${iface.protocol}, ${iface.direction}).`,
      mitigation: `Validate ${iface.data_type} bounds and enforce cryptographic checks on ${iface.name}.`,
      control_code: idx === 0 ? 'LENGTH_CHECK' : 'INTEGRITY_VERIFY',
      attack_tree: {
        root_goal: `Exploit ${iface.name}`,
        gate: 'AND',
        branches: [
          {
            step: `Inject malformed ${iface.data_type}`,
            gate: 'OR',
            leaves: [`Target ${fn ? fn.name : iface.name}`],
          },
        ],
      },
    };
  });

  const cases = threats
    .filter((t) => t.has_validation_case)
    .map((t, idx) => ({
      case_id: `CASE-0${idx + 1}`,
      threat_id: t.id,
      policy: idx === 0 ? 'LENGTH' : 'INTEGRITY',
      title: `Validate ${t.title}`,
      expected_outcome: 'REJECT',
    }));

  return {
    ...project,
    revision: (project.revision || 1) + 1,
    stage: 'ANALYZED',
    architecture_confirmed: true,
    plan: { functions, mappings, threats, cases },
    validation: null,
  };
}

/**
 * Mock T4 Validator: evaluates each validation case into PASS / FAIL / ERROR.
 */
export function mockValidateProject(project) {
  const cases = project.plan?.cases || [];
  const threats = project.plan?.threats || [];

  const results = cases.map((c, idx) => {
    const threat = threats.find((t) => t.id === c.threat_id);
    const isMitigated = threat?.status === 'Mitigated';
    const actual_outcome = isMitigated ? c.expected_outcome : 'ACCEPT';
    const verdict = actual_outcome === c.expected_outcome ? 'PASS' : 'FAIL';

    return {
      case_id: c.case_id,
      threat_id: c.threat_id,
      policy: c.policy,
      expected_outcome: c.expected_outcome,
      actual_outcome,
      verdict,
      evidence:
        verdict === 'PASS'
          ? `Observed ${actual_outcome} matches expected ${c.expected_outcome} for ${c.policy} policy.`
          : `Observed ${actual_outcome} differs from expected ${c.expected_outcome}; mitigation not yet applied.`,
      duration_ms: 210 + idx * 85,
    };
  });

  return {
    ...project,
    revision: (project.revision || 1) + 1,
    stage: 'VALIDATED',
    validation: {
      results,
      summary: {
        total_cases: results.length,
        pass_count: results.filter((r) => r.verdict === 'PASS').length,
        fail_count: results.filter((r) => r.verdict === 'FAIL').length,
        error_count: results.filter((r) => r.verdict === 'ERROR').length,
      },
    },
  };
}

export function generateMarkdownReport(project) {
  const metrics = calculateProjectMetrics(project);
  const components = project.architecture?.components || [];
  const interfaces = project.architecture?.interfaces || [];
  const functions = project.plan?.functions || [];
  const mappings = project.plan?.mappings || [];
  const threats = project.plan?.threats || [];
  const results = project.validation?.results || [];
  const untested = threats.filter((t) => !t.has_validation_case);

  const lines = [
    `# ThreatForge AI — Security Analysis & Validation Report`,
    ``,
    `## 1. Project Summary`,
    `- **Project:** ${project.name}`,
    `- **Project ID:** ${project.project_id}`,
    `- **Revision:** ${project.revision} | **Stage:** ${project.stage}`,
    `- **Target MCU / Platform:** ${project.target_mcu}`,
    `- **Max Risk Score:** ${metrics.maxRiskScore}/25 (${metrics.riskGrade})`,
    ``,
    `## 2. Architecture Summary`,
    `- **Components:** ${components.length} | **Interfaces:** ${interfaces.length}`,
    ...interfaces.map(
      (i) => `- ${i.name} (${i.protocol}, ${i.direction}, confidence ${Math.round((i.confidence || 0) * 100)}%)`
    ),
    ``,
    `## 3. Function Mapping Results (Hungarian Matching)`,
    `| Interface | Matched Function | File | Line | Similarity | Status |`,
    `|---|---|---|---|---|---|`,
    ...mappings.map((m) => {
      const iface = interfaces.find((i) => i.id === m.interface_id);
      const fn = functions.find((f) => f.id === m.function_id);
      return `| ${iface?.name || m.interface_id} | ${fn?.name || '—'} | ${fn?.filename || '—'} | ${fn?.line_number || '—'} | ${Math.round((m.similarity || 0) * 100)}% | ${m.status} |`;
    }),
    ``,
    `## 4. STRIDE Review Findings & Risk Distribution (1–25)`,
    `- **Critical (17–25):** ${metrics.severityCounts.Critical} | **High (10–16):** ${metrics.severityCounts.High} | **Medium (5–9):** ${metrics.severityCounts.Medium} | **Low (1–4):** ${metrics.severityCounts.Low}`,
    ...threats.map(
      (t) =>
        `- **${t.id}** [${t.stride}] ${t.title} — Likelihood ${t.likelihood} × Impact ${t.impact} = **${t.risk_score}/25 (${t.severity})** · ${t.has_validation_case ? 'Has Validation Case' : 'Review-Only'}`
    ),
    ``,
    `## 5. Validation Results & Evidence`,
    ...results.map(
      (r) => `- **${r.case_id}** (${r.policy}): Expected ${r.expected_outcome}, Observed ${r.actual_outcome} → **${r.verdict}** (${r.duration_ms}ms) — ${r.evidence}`
    ),
    ``,
    `## 6. Untested Review-Only Items (${untested.length})`,
    ...(untested.length
      ? untested.map((u) => `- **${u.id}**: ${u.title} (UNTESTED — no validation case mapped)`)
      : ['- None']),
  ];

  return lines.join('\n');
}
