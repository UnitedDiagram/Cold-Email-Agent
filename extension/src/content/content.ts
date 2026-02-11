import { scrapeLinkedInProfile } from "./scraper";
import type { MessageType } from "../shared/types";

/**
 * Content script injected on LinkedIn profile pages.
 * Injects the "Generate Email" button and handles scraping.
 */

const BUTTON_ID = "cold-email-agent-btn";

function injectButton(): void {
  if (document.getElementById(BUTTON_ID)) return;

  const button = document.createElement("button");
  button.id = BUTTON_ID;
  button.innerText = "Generate Email";
  button.setAttribute("aria-label", "Generate cold email from this profile");

  Object.assign(button.style, {
    position: "fixed",
    right: "24px",
    bottom: "24px",
    zIndex: "9999",
    padding: "12px 24px",
    backgroundColor: "#0a66c2",
    color: "#ffffff",
    border: "none",
    borderRadius: "24px",
    fontSize: "14px",
    fontWeight: "600",
    cursor: "pointer",
    boxShadow: "0 4px 12px rgba(0, 0, 0, 0.15)",
    transition: "all 0.2s ease",
    fontFamily: "-apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif",
  });

  button.addEventListener("mouseenter", () => {
    button.style.backgroundColor = "#004182";
    button.style.boxShadow = "0 6px 16px rgba(0, 0, 0, 0.2)";
  });

  button.addEventListener("mouseleave", () => {
    button.style.backgroundColor = "#0a66c2";
    button.style.boxShadow = "0 4px 12px rgba(0, 0, 0, 0.15)";
  });

  button.addEventListener("click", handleScrape);
  document.body.appendChild(button);
}

async function handleScrape(): Promise<void> {
  const button = document.getElementById(BUTTON_ID) as HTMLButtonElement | null;
  if (!button) return;

  const originalText = button.innerText;
  button.innerText = "Scraping...";
  button.disabled = true;
  button.style.opacity = "0.7";

  try {
    const profile = scrapeLinkedInProfile();

    // Send to background service worker
    const response = await chrome.runtime.sendMessage({
      type: "PROFILE_SCRAPED",
      profile,
    } satisfies MessageType);

    if (response?.success) {
      button.innerText = "Email Created!";
      button.style.backgroundColor = "#057642";
      setTimeout(() => {
        button.innerText = originalText;
        button.style.backgroundColor = "#0a66c2";
        button.disabled = false;
        button.style.opacity = "1";
      }, 3000);
    } else {
      throw new Error(response?.error ?? "Unknown error");
    }
  } catch (error) {
    const message = error instanceof Error ? error.message : "Scraping failed";
    button.innerText = "Error";
    button.style.backgroundColor = "#cc1016";
    console.error("[Cold Email Agent]", message);

    setTimeout(() => {
      button.innerText = originalText;
      button.style.backgroundColor = "#0a66c2";
      button.disabled = false;
      button.style.opacity = "1";
    }, 3000);
  }
}

// Listen for messages from popup
chrome.runtime.onMessage.addListener(
  (message: MessageType, _sender, sendResponse) => {
    if (message.type === "SCRAPE_PROFILE") {
      handleScrape().then(() => sendResponse({ success: true }));
      return true; // Keep channel open for async response
    }
    return false;
  }
);

// Inject button when page is ready
if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", injectButton);
} else {
  injectButton();
}

// Re-inject on SPA navigation (LinkedIn uses client-side routing)
const observer = new MutationObserver(() => {
  if (window.location.pathname.startsWith("/in/") && !document.getElementById(BUTTON_ID)) {
    injectButton();
  }
});

observer.observe(document.body, { childList: true, subtree: true });
