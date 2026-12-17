const API_BASE = import.meta.env.VITE_API_BASE_URL || "";

async function request(path, options = {}) {
  const response = await fetch(`${API_BASE}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
    ...options,
  });

  let data = null;
  const contentType = response.headers.get("content-type") || "";
  if (contentType.includes("application/json")) {
    data = await response.json();
  } else {
    const text = await response.text();
    data = text ? { detail: text } : null;
  }

  if (!response.ok) {
    const detail = data?.detail;
    const message = Array.isArray(detail)
      ? detail.map((d) => `${d.loc?.slice(1).join(".") || "field"}: ${d.msg}`).join("; ")
      : detail || `Request failed (${response.status})`;
    const err = new Error(message);
    err.status = response.status;
    err.payload = data;
    throw err;
  }

  return data;
}

export const api = {
  getHealth: () => request("/api/health"),
  getSamples: () => request("/api/incidents/samples"),
  listIncidents: (params = {}) => {
    const qs = new URLSearchParams();
    if (params.service_name) qs.set("service_name", params.service_name);
    if (params.severity) qs.set("severity", params.severity);
    if (params.status) qs.set("status", params.status);
    if (params.limit) qs.set("limit", String(params.limit));
    const query = qs.toString();
    return request(`/api/incidents${query ? `?${query}` : ""}`);
  },
  getIncident: (incidentId) => request(`/api/incidents/${encodeURIComponent(incidentId)}`),
  submitIncident: (payload) =>
    request("/api/incidents", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  submitFeedback: (incidentId, payload) =>
    request(`/api/incidents/${encodeURIComponent(incidentId)}/feedback`, {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  getMemoryInsights: (limit = 50) => request(`/api/memory/insights?limit=${limit}`),
  reflectMemories: (query, budget = "mid") =>
    request("/api/memory/reflect", {
      method: "POST",
      body: JSON.stringify({ query, budget }),
    }),
};
