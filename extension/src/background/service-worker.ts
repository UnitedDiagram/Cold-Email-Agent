import type { MessageType, LinkedInProfile } from "../shared/types";

const API_BASE_URL = "http://localhost:8000/api/v1";

/**
 * Background service worker — handles auth and API calls.
 * Runs in the extension's background context (Manifest V3).
 */

chrome.runtime.onMessage.addListener(
  (message: MessageType, _sender, sendResponse) => {
    if (message.type === "PROFILE_SCRAPED") {
      handleProfileScraped(message.profile)
        .then((result) => sendResponse({ success: true, data: result }))
        .catch((error) =>
          sendResponse({
            success: false,
            error: error instanceof Error ? error.message : "Unknown error",
          })
        );
      return true; // Keep channel open for async
    }

    if (message.type === "GET_AUTH_TOKEN") {
      chrome.storage.local.get(["access_token"], (result) => {
        sendResponse({ token: result.access_token ?? null });
      });
      return true;
    }

    return false;
  }
);

async function handleProfileScraped(profile: LinkedInProfile): Promise<unknown> {
  const token = await getStoredToken();
  if (!token) {
    throw new Error("Not authenticated. Please log in via the extension popup.");
  }

  const response = await fetch(`${API_BASE_URL}/profiles/process`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify(profile),
  });

  if (!response.ok) {
    const errorText = await response.text();
    throw new Error(`API error ${response.status}: ${errorText}`);
  }

  return response.json();
}

function getStoredToken(): Promise<string | null> {
  return new Promise((resolve) => {
    chrome.storage.local.get(["access_token"], (result) => {
      resolve(result.access_token ?? null);
    });
  });
}
