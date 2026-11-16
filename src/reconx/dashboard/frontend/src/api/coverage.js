/**
 * Horizon Capability Coverage & Audit API Client (Stage 363).
 * Interacts with /api/v1/coverage endpoints.
 */

import { apiFetch } from './client';

export async function getCoverageSummary() {
  const res = await apiFetch('/api/v1/coverage/summary');
  if (!res.ok) {
    throw new Error(`Failed to fetch coverage summary: ${res.statusText}`);
  }
  return res.json();
}

export async function getCoverageMatrix(category = null) {
  let url = '/api/v1/coverage/matrix';
  if (category) {
    url += `?category=${encodeURIComponent(category)}`;
  }
  const res = await apiFetch(url);
  if (!res.ok) {
    throw new Error(`Failed to fetch coverage matrix: ${res.statusText}`);
  }
  return res.json();
}

export async function getCoverageGaps(priority = null) {
  let url = '/api/v1/coverage/gaps';
  if (priority) {
    url += `?priority=${encodeURIComponent(priority)}`;
  }
  const res = await apiFetch(url);
  if (!res.ok) {
    throw new Error(`Failed to fetch gap register: ${res.statusText}`);
  }
  return res.json();
}

export async function getSchemaParity() {
  const res = await apiFetch('/api/v1/coverage/schema-parity');
  if (!res.ok) {
    throw new Error(`Failed to fetch schema parity report: ${res.statusText}`);
  }
  return res.json();
}

export async function getStage363Status() {
  const res = await apiFetch('/stage-363/status');
  if (!res.ok) {
    throw new Error(`Failed to fetch Stage 363 status: ${res.statusText}`);
  }
  return res.json();
}
