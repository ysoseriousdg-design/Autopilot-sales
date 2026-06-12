/**
 * Autopilot Sales - API Client
 * 
 * Handles communication with the backend API.
 * Falls back to mock data when the backend is unavailable.
 */

const API_BASE = '/api';

async function fetchJSON(url, options = {}) {
  try {
    const res = await fetch(`${API_BASE}${url}`, {
      headers: { 'Content-Type': 'application/json', ...options.headers },
      ...options,
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return await res.json();
  } catch (err) {
    console.warn(`API ${url} failed, using mock:`, err.message);
    return null;
  }
}

export const api = {
  // Overview / Analytics
  getOverview: () => fetchJSON('/analytics/overview'),
  getFunnel: () => fetchJSON('/analytics/funnel'),
  getDailyStats: () => fetchJSON('/analytics/daily-stats'),
  getHeatmap: () => fetchJSON('/analytics/heatmap'),

  // Campaigns
  listCampaigns: () => fetchJSON('/campaigns'),
  getCampaign: (id) => fetchJSON(`/campaigns/${id}`),
  createCampaign: (data) => fetchJSON('/campaigns', {
    method: 'POST',
    body: JSON.stringify(data),
  }),
  updateCampaign: (id, updates) => fetchJSON(`/campaigns/${id}`, {
    method: 'PATCH',
    body: JSON.stringify(updates),
  }),

  // Leads
  listLeads: (params = {}) => {
    const qs = new URLSearchParams(params).toString();
    return fetchJSON(`/leads?${qs}`);
  },
  getLead: (id) => fetchJSON(`/leads/${id}`),
  approveLead: (id) => fetchJSON(`/leads/${id}/approve`, { method: 'POST' }),

  // Billing
  createCheckoutSession: (priceId) => fetchJSON('/billing/create-checkout-session', {
    method: 'POST',
    body: JSON.stringify({ price_id: priceId }),
  }),
  getUsage: () => fetchJSON('/billing/usage'),
  getPortal: () => fetchJSON('/billing/portal', { method: 'POST' }),
  topUp: (amount) => fetchJSON('/billing/top-up', {
    method: 'POST',
    body: JSON.stringify({ amount }),
  }),
};