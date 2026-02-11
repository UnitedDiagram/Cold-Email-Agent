import React from "react";
import { useAuth } from "../hooks/useAuth";

export const DashboardPage: React.FC = () => {
  const { user } = useAuth();

  return (
    <div>
      <div style={styles.welcome}>
        <h2 style={styles.heading}>Welcome, {user?.display_name}</h2>
        <p style={styles.text}>
          Your Cold Email Agent is ready. Open a LinkedIn profile and click
          &quot;Generate Email&quot; to get started.
        </p>
      </div>

      <div style={styles.grid}>
        <div style={styles.card}>
          <h3 style={styles.cardTitle}>How It Works</h3>
          <ol style={styles.list}>
            <li>Install the Chrome extension</li>
            <li>Navigate to a LinkedIn profile</li>
            <li>Click &quot;Generate Email&quot;</li>
            <li>A personalized draft appears in your Outlook</li>
          </ol>
        </div>

        <div style={styles.card}>
          <h3 style={styles.cardTitle}>Status</h3>
          <div style={styles.statusRow}>
            <span>Extension</span>
            <span style={styles.statusBadge}>Phase 1</span>
          </div>
          <div style={styles.statusRow}>
            <span>Email Generation</span>
            <span style={styles.statusPending}>Phase 2</span>
          </div>
          <div style={styles.statusRow}>
            <span>Outlook Integration</span>
            <span style={styles.statusPending}>Phase 2</span>
          </div>
        </div>
      </div>
    </div>
  );
};

const styles: Record<string, React.CSSProperties> = {
  welcome: {
    marginBottom: "32px",
  },
  heading: {
    fontSize: "24px",
    fontWeight: 700,
    marginBottom: "8px",
  },
  text: {
    fontSize: "15px",
    color: "var(--color-text-secondary)",
    lineHeight: "1.5",
  },
  grid: {
    display: "grid",
    gridTemplateColumns: "repeat(auto-fit, minmax(300px, 1fr))",
    gap: "24px",
  },
  card: {
    backgroundColor: "#fff",
    borderRadius: "var(--radius)",
    padding: "24px",
    boxShadow: "var(--shadow)",
  },
  cardTitle: {
    fontSize: "16px",
    fontWeight: 600,
    marginBottom: "16px",
  },
  list: {
    paddingLeft: "20px",
    fontSize: "14px",
    lineHeight: "2",
    color: "var(--color-text-secondary)",
  },
  statusRow: {
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
    padding: "8px 0",
    borderBottom: "1px solid var(--color-border)",
    fontSize: "14px",
  },
  statusBadge: {
    backgroundColor: "#e8f5e8",
    color: "var(--color-success)",
    padding: "2px 10px",
    borderRadius: "12px",
    fontSize: "12px",
    fontWeight: 600,
  },
  statusPending: {
    backgroundColor: "#f0f0f0",
    color: "#888",
    padding: "2px 10px",
    borderRadius: "12px",
    fontSize: "12px",
    fontWeight: 600,
  },
};
