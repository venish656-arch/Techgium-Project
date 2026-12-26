const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1';

async function requestJson(path, options = {}) {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 1800);
  try {
    const res = await fetch(`${API_BASE_URL}${path}`, {
      ...options,
      signal: controller.signal,
      headers: {
        'Content-Type': 'application/json',
        ...(options.headers || {}),
      },
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return await res.json();
  } finally {
    clearTimeout(timeout);
  }
}

export const threatforgeClient = {
  baseUrl: API_BASE_URL,

  async checkBackendHealth() {
    try {
      const data = await requestJson('/health');
      return { connected: true, mode: 'FastAPI Live', info: data };
    } catch {
      return { connected: false, mode: 'Local Simulation Engine' };
    }
  },

  async runArtifactPipeline(payload) {
    try {
      return await requestJson('/pipeline/analyze', {
        method: 'POST',
        body: JSON.stringify(payload),
      });
    } catch {
      return null; // Caller falls back to deterministic local pipeline
    }
  },

  async executeValidationTest(testCase, threatStatus) {
    try {
      return await requestJson('/validation/run', {
        method: 'POST',
        body: JSON.stringify({ testId: testCase.id, threatId: testCase.threatId, threatStatus }),
      });
    } catch {
      return null;
    }
  },
};
