import axios from 'axios';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

// Create axios instance with base configuration
const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

/**
 * Generate STL file from natural language prompt.
 * @param {string} prompt - The natural language description of the 3D model
 * @returns {Promise<Blob>} - The STL file as a Blob
 */
export async function generateSTL(prompt) {
  const response = await api.post('/generate', { prompt }, {
    responseType: 'blob',
  });
  return response.data;
}

/**
 * Stream workflow state updates in real-time.
 * @param {string} prompt - The natural language description
 * @param {function} onEvent - Callback for each state update event
 * @returns {Promise<void>}
 */
export async function streamGeneration(prompt, onEvent) {
  const response = await fetch(`${API_BASE_URL}/generate/stream`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify({ prompt }),
  });

  if (!response.ok) {
    throw new Error(`Stream request failed: ${response.statusText}`);
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();

  try {
    while (true) {
      const { done, value } = await reader.read();
      
      if (done) break;

      const chunk = decoder.decode(value);
      const lines = chunk.split('\n');

      for (const line of lines) {
        if (line.startsWith('data: ')) {
          const data = line.slice(6);
          if (data === '[DONE]') continue;
          
          try {
            const event = JSON.parse(data);
            onEvent(event);
          } catch (e) {
            console.warn('Failed to parse SSE event:', e);
          }
        }
      }
    }
  } finally {
    reader.releaseLock();
  }
}

/**
 * Get a previously generated STL file by filename.
 * @param {string} filename - The STL filename
 * @returns {Promise<Blob>} - The STL file as a Blob
 */
export async function getSTLFile(filename) {
  const response = await api.get(`/stl/${filename}`, {
    responseType: 'blob',
  });
  return response.data;
}

/**
 * List all files in the workspace.
 * @returns {Promise<Array>} - Array of file objects
 */
export async function listWorkspaceFiles() {
  const response = await api.get('/workspace/list');
  return response.data.files || [];
}

/**
 * Check API health status.
 * @returns {Promise<Object>} - Health status object
 */
export async function checkHealth() {
  const response = await api.get('/health');
  return response.data;
}

export default api;
