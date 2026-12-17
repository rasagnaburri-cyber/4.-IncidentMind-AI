import React, { useCallback, useEffect, useState } from "react";
import { api } from "./api/client";
import { Layout } from "./components/Layout";
import { AnalysisPage } from "./pages/AnalysisPage";
import { DashboardPage } from "./pages/DashboardPage";
import { HistoryPage } from "./pages/HistoryPage";
import { MemoryInsightsPage } from "./pages/MemoryInsightsPage";
import { SubmitIncidentPage } from "./pages/SubmitIncidentPage";

export default function App() {
  const [activeTab, setActiveTab] = useState("dashboard");
  const [darkMode, setDarkMode] = useState(true);

  const [health, setHealth] = useState(null);
  const [incidents, setIncidents] = useState([]);
  const [incidentsLoading, setIncidentsLoading] = useState(false);
  const [incidentsError, setIncidentsError] = useState(null);

  const [memoryInsights, setMemoryInsights] = useState(null);
  const [memoryLoading, setMemoryLoading] = useState(false);

  const [activeAnalysis, setActiveAnalysis] = useState(null);
  const [activeDetail, setActiveDetail] = useState(null);

  useEffect(() => {
    const root = document.documentElement;
    if (darkMode) root.classList.add("dark");
    else root.classList.remove("dark");
  }, [darkMode]);

  const refreshHealth = useCallback(async () => {
    try {
      const h = await api.getHealth();
      setHealth(h);
    } catch (err) {
      setHealth({
        status: "degraded",
        hindsight_connected: false,
        groq_configured: false,
        missing_configuration: [`Backend API unreachable: ${err.message}`],
      });
    }
  }, []);

  const refreshIncidents = useCallback(async () => {
    setIncidentsLoading(true);
    setIncidentsError(null);
    try {
      const list = await api.listIncidents({ limit: 100 });
      setIncidents(list);
    } catch (err) {
      setIncidentsError(err.message);
    } finally {
      setIncidentsLoading(false);
    }
  }, []);

  const refreshMemory = useCallback(async () => {
    setMemoryLoading(true);
    try {
      const data = await api.getMemoryInsights(50);
      setMemoryInsights(data);
    } catch {
      // handled cleanly inside MemoryInsightsPage
    } finally {
      setMemoryLoading(false);
    }
  }, []);

  useEffect(() => {
    refreshHealth();
    refreshIncidents();
    refreshMemory();
  }, [refreshHealth, refreshIncidents, refreshMemory]);

  const handleIncidentAnalyzed = (envelope) => {
    setActiveAnalysis(envelope);
    setActiveDetail(envelope.incident);
    setActiveTab("analysis");
    refreshIncidents();
    refreshMemory();
  };

  const handleOpenIncident = async (incidentId) => {
    try {
      const detail = await api.getIncident(incidentId);
      setActiveAnalysis(null);
      setActiveDetail(detail);
      setActiveTab("analysis");
    } catch (err) {
      setIncidentsError(err.message);
    }
  };

  const handleSubmitFeedback = async (incidentId, payload) => {
    const resp = await api.submitFeedback(incidentId, payload);
    setActiveDetail(resp.incident);
    if (activeAnalysis && activeAnalysis.incident?.incident_id === incidentId) {
      setActiveAnalysis({ ...activeAnalysis, incident: resp.incident });
    }
    refreshIncidents();
    refreshMemory();
    return resp;
  };

  return (
    <Layout
      activeTab={activeTab}
      onNavigate={setActiveTab}
      darkMode={darkMode}
      onToggleTheme={() => setDarkMode((v) => !v)}
      health={health}
      onRefreshHealth={refreshHealth}
    >
      {activeTab === "dashboard" && (
        <DashboardPage
          incidents={incidents}
          health={health}
          memoryInsights={memoryInsights}
          loading={incidentsLoading}
          error={incidentsError}
          onNavigate={setActiveTab}
          onOpenIncident={handleOpenIncident}
        />
      )}

      {activeTab === "submit" && (
        <SubmitIncidentPage health={health} onAnalyzed={handleIncidentAnalyzed} />
      )}

      {activeTab === "analysis" && (
        <AnalysisPage
          analysisEnvelope={activeAnalysis}
          incidentDetail={activeDetail}
          onSelectIncident={handleOpenIncident}
          onSubmitFeedback={handleSubmitFeedback}
          onNavigate={setActiveTab}
        />
      )}

      {activeTab === "history" && (
        <HistoryPage
          incidents={incidents}
          loading={incidentsLoading}
          error={incidentsError}
          onOpenIncident={handleOpenIncident}
          onRefresh={refreshIncidents}
        />
      )}

      {activeTab === "memory" && (
        <MemoryInsightsPage
          insights={memoryInsights}
          loading={memoryLoading}
          onRefresh={refreshMemory}
        />
      )}
    </Layout>
  );
}
