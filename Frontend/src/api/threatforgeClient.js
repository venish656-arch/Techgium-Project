import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1';

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 1800,
  headers: {
    'Content-Type': 'application/json',
  },
});

function normalizePipelineResponse(data) {
  if (!data) return null;
  const components = data.components || [];
  const functions = (data.firmware_functions || []).map((fn) => ({
    ...fn,
    filename: fn.file || fn.filename || '',
  }));
  const mappings = (data.hungarian_matches || []).map((m) => ({
    ...m,
    similarity: m.confidence ?? m.similarity ?? 0,
  }));
  const threats = (data.threats || []).map((t) => ({
    ...t,
    has_validation_case: Boolean(t.has_validation_case ?? true),
  }));

  return {
    project_id: data.project_id,
    name: data.name,
    target_mcu: data.target_mcu,
    trust_boundaries: data.trust_boundaries || [],
    architecture: {
      components,
      interfaces: data.interfaces || [],
    },
    plan: {
      functions,
      mappings,
      threats,
      cases: data.cases || [],
    },
  };
}

function normalizeValidationResponse(data) {
  if (!data) return null;
  return {
    ...data,
    case_id: data.test_id,
    threat_id: data.threat_id,
    verdict: data.verdict,
    actual_outcome: data.verdict === 'PASS' ? 'EXPECTED_MATCH' : data.verdict,
    evidence: data.logs,
    duration_ms: data.execution_time_ms,
  };
}

export const threatforgeClient = {
  baseUrl: API_BASE_URL,

  async checkBackendHealth() {
    try {
      const { data } = await apiClient.get('/health');
      return { connected: true, mode: 'FastAPI Live', info: data };
    } catch {
      return { connected: false, mode: 'Local Simulation Engine' };
    }
  },

  async runArtifactPipeline(payload) {
    try {
      const requestBody = {
        name: payload.name,
        target_mcu: payload.target_mcu ?? payload.targetMcu ?? '',
        description: payload.description ?? null,
        arxml_content: payload.arxml_content ?? null,
        firmware_content: payload.firmware_content ?? null,
        diagram_summary: payload.diagram_summary ?? null,
      };
      const { data } = await apiClient.post('/pipeline/analyze', requestBody);
      return normalizePipelineResponse(data);
    } catch {
      return null; // Caller falls back to deterministic local pipeline
    }
  },

  async executeValidationTest(testCase, threatStatus) {
    try {
      const { data } = await apiClient.post('/validation/run', {
        testId: testCase.case_id ?? testCase.id,
        threatId: testCase.threat_id ?? testCase.threatId,
        threatStatus,
      });
      return normalizeValidationResponse(data);
    } catch {
      return null;
    }
  },

  async createProject(payload) {
    const result = await this.runArtifactPipeline({
      name: payload.name,
      target_mcu: payload.target_mcu ?? payload.targetMcu ?? '',
      description: payload.description ?? null,
      diagram_summary: payload.architecture_filename
        ? `Uploaded ${payload.architecture_filename}`
        : null,
    });
    if (!result) {
      throw new Error('Failed to create project via /pipeline/analyze');
    }
    return {
      ...result,
      stage: 'REVIEW',
      architecture_confirmed: false,
      plan: null,
      validation: null,
    };
  },

  async analyzeProject(projectId, architecture) {
    const result = await this.runArtifactPipeline({
      name: architecture?.name || projectId,
      target_mcu: architecture?.target_mcu || '',
      description: architecture?.description || null,
    });
    if (!result) {
      throw new Error('Failed to analyze project via /pipeline/analyze');
    }
    return {
      ...result,
      project_id: projectId,
      architecture: architecture || result.architecture,
      stage: 'ANALYZED',
      architecture_confirmed: true,
    };
  },

  async validateProject(project) {
    const cases = project?.plan?.cases || [];
    const threats = project?.plan?.threats || [];
    const results = [];

    for (const c of cases) {
      const threat = threats.find((t) => t.id === c.threat_id);
      const res = await this.executeValidationTest(c, threat?.status || 'Open');
      if (res) results.push(res);
    }

    const passCount = results.filter((r) => r.verdict === 'PASS').length;
    const failCount = results.filter((r) => r.verdict === 'FAIL').length;

    return {
      ...project,
      validation: {
        results,
        summary: {
          pass_count: passCount,
          fail_count: failCount,
        },
      },
    };
  },
};
