// Configuration
const API = "http://localhost:5123";
const THRESHOLD = 0.85; // Higher threshold for less noise

// Map features to user-friendly descriptions
const featureDescriptions = {
  'having_IPhaving_IP_Address': 'Uses an IP address instead of a domain name',
  'URLURL_Length': 'Unusually long URL',
  'Shortining_Service': 'Uses a URL shortening service',
  'having_At_Symbol': 'Contains @ symbol in URL',
  'double_slash_redirecting': 'Contains suspicious redirect (//) in URL',
  'Prefix_Suffix': 'Uses hyphens in domain name',
  'having_Sub_Domain': 'Has multiple subdomains',
  'port': 'Uses non-standard port number',
  'HTTPS_token': 'Contains HTTPS in unusual location'
};

// Helper function to handle potential phishing sites
function handlePotentialPhishing(url, tabId, score, reasons) {
  // Increment threat counter
  chrome.storage.local.get({ threatsBlocked: 0 }, function(data) {
    chrome.storage.local.set({ threatsBlocked: data.threatsBlocked + 1 });
  });

  // Construct warning URL with detailed information
  const params = new URLSearchParams({
    u: url,
    p: score.toFixed(3),
    r: reasons.join(',')
  });

  const warn = chrome.runtime.getURL("blocked.html") + "?" + params.toString();
  
  // Update the tab to show our warning page
  chrome.tabs.update(tabId, { url: warn });

  // Show notification if enabled
  chrome.storage.local.get({ settings: { showNotifications: false } }, function(data) {
    if (data.settings.showNotifications) {
      chrome.notifications.create({
        type: 'basic',
        iconUrl: 'icon128.png',
        title: 'PhishGuard Warning',
        message: 'Blocked access to suspicious site: ' + url
      });
    }
  });
}

// Initialize extension state
chrome.runtime.onInstalled.addListener(() => {
  chrome.storage.local.set({
    urlsScanned: 0,
    threatsBlocked: 0,
    emailsScanned: 0,
    settings: {
      enableUrlCheck: true,
      enableEmailCheck: true,
      showNotifications: false
    }
  });
});

// Listen for messages from popup and blocked page
chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  if (message.type === 'settingsUpdated') {
    // Update our local settings if needed
    console.log('Settings updated');
    // Send confirmation back to popup
    sendResponse({ status: 'ok' });
  } else if (message.type === 'proceedToSite') {
    // User has chosen to proceed to the blocked site
    const bypassUrl = message.url;
    // Validate URL to prevent open redirect
    if (!bypassUrl || !bypassUrl.startsWith('http')) {
      sendResponse({ status: 'error', message: 'Invalid URL' });
      return;
    }
    chrome.tabs.update(sender.tab.id, { url: bypassUrl });
    sendResponse({ status: 'proceeding' });
  }
  // Must return true if response is sent asynchronously
  return true;
});

// Listen for navigation errors
chrome.webNavigation.onErrorOccurred.addListener((details) => {
  // If there's a navigation error, check if it's our warning page
  if (details.url.startsWith(chrome.runtime.getURL("blocked.html"))) {
    return; // Don't interfere with our own warning page
  }
  
  // Handle DNS and connection errors specifically
  if (details.error.includes('DNS_PROBE_FINISHED_NXDOMAIN') || 
      details.error.includes('ERR_NAME_NOT_RESOLVED') ||
      details.error.includes('ERR_CONNECTION_REFUSED')) {
    handlePotentialPhishing(details.url, details.tabId, 1.0, ['Suspicious DNS/connection pattern']);
  }
});

chrome.webNavigation.onCommitted.addListener(async (details) => {
  // Get current settings
  const { settings } = await chrome.storage.local.get({
    settings: {
      enableUrlCheck: true,
      showNotifications: false
    }
  });

  // Skip if URL checking is disabled
  if (!settings.enableUrlCheck) return;

  try {
    // Ignore chrome:// and extension pages
    if (!/^https?:/.test(details.url)) return;

    // Query the ML model with timeout
    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), 5000); // 5 second timeout

    try {
      const res = await fetch(`${API}/classify_url`, {
        method: "POST",
        headers: {"Content-Type": "application/json"},
        body: JSON.stringify({ url: details.url }),
        signal: controller.signal
      });
      clearTimeout(timeoutId);
      if (!res.ok) {
        throw new Error(`HTTP ${res.status}`);
      }
      const data = await res.json();

      if (data.label === "phishing" && data.score >= THRESHOLD) {
        // Build list of reasons why this URL was flagged
        const reasons = [];
        if (data.features) {
          const featureNames = Object.keys(featureDescriptions);
          data.features.forEach((feature, index) => {
            if (feature === -1 && featureNames[index]) {
              reasons.push(featureDescriptions[featureNames[index]] || featureNames[index]);
            }
          });
        }

        // Construct warning URL with detailed information
        const params = new URLSearchParams({
          u: details.url,
          p: data.score.toFixed(3),
          r: reasons.join(',')
        });

        handlePotentialPhishing(details.url, details.tabId, data.score, reasons);
      }
    } catch (e) {
      console.warn('PhishGuard API error');
      clearTimeout(timeoutId);
    }
  } catch (e) {
    console.warn('PhishGuard error:', e);
  }
});
