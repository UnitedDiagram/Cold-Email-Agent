import React, { useCallback, useEffect, useState } from "react";

const API_BASE_URL = "http://localhost:8000/api/v1";

interface UserInfo {
  email: string;
  display_name: string;
}

export const Popup: React.FC = () => {
  const [user, setUser] = useState<UserInfo | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    checkAuth();
  }, []);

  const checkAuth = async () => {
    try {
      const result = await chrome.storage.local.get(["access_token"]);
      if (result.access_token) {
        const response = await fetch(`${API_BASE_URL}/auth/me`, {
          headers: { Authorization: `Bearer ${result.access_token}` },
        });
        if (response.ok) {
          const data = await response.json();
          setUser(data);
        } else {
          await chrome.storage.local.remove(["access_token"]);
        }
      }
    } catch {
      setError("Could not connect to server");
    } finally {
      setLoading(false);
    }
  };

  const handleLogin = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const response = await fetch(`${API_BASE_URL}/auth/login`);
      const data = await response.json();
      // Open the Microsoft login page in a new tab
      chrome.tabs.create({ url: data.authorization_url });
    } catch {
      setError("Could not initiate login");
    } finally {
      setLoading(false);
    }
  }, []);

  const handleLogout = useCallback(async () => {
    await chrome.storage.local.remove(["access_token"]);
    setUser(null);
  }, []);

  if (loading) {
    return (
      <div style={styles.container}>
        <div style={styles.header}>
          <h1 style={styles.title}>Cold Email Agent</h1>
        </div>
        <div style={styles.body}>
          <p style={styles.text}>Loading...</p>
        </div>
      </div>
    );
  }

  return (
    <div style={styles.container}>
      <div style={styles.header}>
        <h1 style={styles.title}>Cold Email Agent</h1>
      </div>
      <div style={styles.body}>
        {error && <p style={styles.error}>{error}</p>}

        {user ? (
          <div>
            <p style={styles.text}>
              Signed in as <strong>{user.display_name}</strong>
            </p>
            <p style={styles.subtext}>{user.email}</p>
            <p style={styles.instruction}>
              Navigate to a LinkedIn profile and click the
              &quot;Generate Email&quot; button.
            </p>
            <button style={styles.logoutButton} onClick={handleLogout}>
              Sign Out
            </button>
          </div>
        ) : (
          <div>
            <p style={styles.text}>
              Sign in with your Microsoft account to get started.
            </p>
            <button style={styles.loginButton} onClick={handleLogin}>
              Sign in with Microsoft
            </button>
          </div>
        )}
      </div>
    </div>
  );
};

const styles: Record<string, React.CSSProperties> = {
  container: {
    display: "flex",
    flexDirection: "column",
  },
  header: {
    padding: "16px 20px",
    backgroundColor: "#0a66c2",
    color: "#fff",
  },
  title: {
    fontSize: "16px",
    fontWeight: 600,
  },
  body: {
    padding: "20px",
  },
  text: {
    fontSize: "14px",
    marginBottom: "8px",
    lineHeight: "1.4",
  },
  subtext: {
    fontSize: "12px",
    color: "#666",
    marginBottom: "16px",
  },
  instruction: {
    fontSize: "13px",
    color: "#444",
    marginBottom: "16px",
    lineHeight: "1.4",
    padding: "12px",
    backgroundColor: "#e8f4f8",
    borderRadius: "8px",
  },
  error: {
    fontSize: "13px",
    color: "#cc1016",
    marginBottom: "12px",
    padding: "8px 12px",
    backgroundColor: "#ffeced",
    borderRadius: "6px",
  },
  loginButton: {
    width: "100%",
    padding: "10px 16px",
    backgroundColor: "#0a66c2",
    color: "#fff",
    border: "none",
    borderRadius: "24px",
    fontSize: "14px",
    fontWeight: 600,
    cursor: "pointer",
    marginTop: "8px",
  },
  logoutButton: {
    width: "100%",
    padding: "8px 16px",
    backgroundColor: "transparent",
    color: "#666",
    border: "1px solid #ddd",
    borderRadius: "24px",
    fontSize: "13px",
    cursor: "pointer",
  },
};
