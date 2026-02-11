import React from "react";
import { useAuth } from "../hooks/useAuth";

export const LoginPage: React.FC = () => {
  const { login } = useAuth();

  return (
    <div style={styles.container}>
      <div style={styles.card}>
        <h1 style={styles.title}>Cold Email Agent</h1>
        <p style={styles.subtitle}>
          Generate personalized cold emails from LinkedIn profiles.
        </p>
        <button style={styles.button} onClick={login}>
          Sign in with Microsoft
        </button>
      </div>
    </div>
  );
};

const styles: Record<string, React.CSSProperties> = {
  container: {
    display: "flex",
    justifyContent: "center",
    alignItems: "center",
    minHeight: "100vh",
    padding: "24px",
  },
  card: {
    backgroundColor: "#fff",
    borderRadius: "12px",
    padding: "48px",
    textAlign: "center",
    boxShadow: "0 4px 24px rgba(0, 0, 0, 0.08)",
    maxWidth: "420px",
    width: "100%",
  },
  title: {
    fontSize: "28px",
    fontWeight: 700,
    marginBottom: "8px",
    color: "var(--color-primary)",
  },
  subtitle: {
    fontSize: "15px",
    color: "var(--color-text-secondary)",
    marginBottom: "32px",
    lineHeight: "1.5",
  },
  button: {
    width: "100%",
    padding: "12px 24px",
    backgroundColor: "var(--color-primary)",
    color: "#fff",
    border: "none",
    borderRadius: "24px",
    fontSize: "15px",
    fontWeight: 600,
  },
};
