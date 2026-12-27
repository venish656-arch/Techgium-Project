import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1';

const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 1800,
  headers: {
    'Content-Type': 'application/json',
  },
});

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
      const { data } = await apiClient.post('/pipeline/analyze', payload);
      return data;
    } catch {
      return null; // Caller falls back to deterministic local pipeline
    }
  },

  async executeValidationTest(testCase, threatStatus) {
    try {
      const { data } = await apiClient.post('/validation/run', {
        testId: testCase.id,
        threatId: testCase.threatId,
        threatStatus,
      });
      return data;
    } catch {
      return null;
    }
  },
};
