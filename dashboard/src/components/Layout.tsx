import React from "react";
import { useAuth } from "../hooks/useAuth";

export const Layout: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const { user, logout } = useAuth();

  return (
    <div>
      <header style={styles.header}>
        <div style={styles.headerInner}>
          <h1 style={styles.logo}>Cold Email Agent</h1>
          {user && (
            <div style={styles.userSection}>
              <span style={styles.userName}>{user.display_name}</span>
              <button style={styles.logoutBtn} onClick={logout}>
                Sign Out
              </button>
            </div>
          )}
        </div>
      </header>
      <main style={styles.main}>{children}</main>
    </div>
  );
};

const styles: Record<string, React.CSSProperties> = {
  header: {
    backgroundColor: "#fff",
    borderBottom: "1px solid var(--color-border)",
    padding: "0 24px",
    boxShadow: "var(--shadow)",
  },
  headerInner: {
    maxWidth: "1200px",
    margin: "0 auto",
    display: "flex",
    justifyContent: "space-between",
    alignItems: "center",
    height: "56px",
  },
  logo: {
    fontSize: "18px",
    fontWeight: 700,
    color: "var(--color-primary)",
  },
  userSection: {
    display: "flex",
    alignItems: "center",
    gap: "12px",
  },
  userName: {
    fontSize: "14px",
    color: "var(--color-text-secondary)",
  },
  logoutBtn: {
    padding: "6px 16px",
    backgroundColor: "transparent",
    color: "var(--color-text-secondary)",
    border: "1px solid var(--color-border)",
    borderRadius: "20px",
    fontSize: "13px",
  },
  main: {
    maxWidth: "1200px",
    margin: "0 auto",
    padding: "32px 24px",
  },
};
