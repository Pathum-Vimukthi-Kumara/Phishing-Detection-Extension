const API = "http://localhost:5123";
const THRESHOLD = 0.70;

// Cache for URL classification results
const urlCache = new Map();

async function classifyUrl(url) {
  if (urlCache.has(url)) {
    return urlCache.get(url);
  }
  
  const res = await fetch(`${API}/classify_url`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ url })
  });
  if (!res.ok) {
    throw new Error(`HTTP ${res.status}`);
  }
  const result = await res.json();
  // Limit cache size to prevent memory leaks
  if (urlCache.size > 1000) {
    const firstKey = urlCache.keys().next().value;
    urlCache.delete(firstKey);
  }
  urlCache.set(url, result);
  return result;
}

async function classifyText(text) {
  const res = await fetch(`${API}/classify_email`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ text })
  });
  if (!res.ok) {
    throw new Error(`HTTP ${res.status}`);
  }
  return res.json();
}

function mark(el, label, score) {
  const banner = document.createElement("div");
  banner.textContent = `${label.toUpperCase()} • score=${score.toFixed(3)}`;
  banner.style.cssText = "position:fixed;top:0;left:0;right:0;padding:10px 14px;background:#111;color:#fff;z-index:999999;font-weight:600;text-align:center";
  document.body.appendChild(banner);
}

// Add tooltip element to show warnings
let tooltip = document.createElement('div');
tooltip.className = 'phishguard-tooltip';
tooltip.style.display = 'none';
tooltip.style.position = 'fixed';  // Changed to fixed positioning
tooltip.style.zIndex = '999999';   // Ensure it's above other elements
document.body.appendChild(tooltip);

// Log to console for debugging
console.log('PhishGuard: Tooltip element created');

// Handle link hover events
async function handleLinkHover(event) {
  const link = event.target.closest('a');
  if (!link) return;

  const url = link.href;
  if (!url || url.startsWith('javascript:') || url.startsWith('data:') || url.startsWith('vbscript:')) return;

  try {
    const result = await classifyUrl(url);
    if (result.label === 'phishing' && result.score >= THRESHOLD) {
      link.classList.add('phishguard-warning-link');
      
      // Position and show tooltip
      tooltip.textContent = `⚠️ Warning: This link appears suspicious (${Math.round(result.score * 100)}% risk)`;
      tooltip.style.display = 'block';
      
      // Position tooltip above the link
      const rect = link.getBoundingClientRect();
      tooltip.style.left = rect.left + (rect.width / 2) - (tooltip.offsetWidth / 2) + 'px';
      tooltip.style.top = rect.top - tooltip.offsetHeight - 10 + 'px';
    }
  } catch (e) {
    console.warn('PhishGuard link check failed:', e);
  }
}

function handleLinkHoverOut() {
  tooltip.style.display = 'none';
}

// Add link hover listeners
document.addEventListener('mouseover', handleLinkHover);
document.addEventListener('mouseout', handleLinkHoverOut);

// Improved Gmail scanning with MutationObserver
function createGmailObserver() {
  return new MutationObserver(async (mutations) => {
    for (const mutation of mutations) {
      if (mutation.type !== 'childList' || !mutation.addedNodes.length) continue;
      const emailBody = document.querySelector(".a3s");
      if (emailBody && !emailBody.dataset.scanned) {
        const text = emailBody.innerText || "";
        if (text.trim().length < 40) continue;
        
        emailBody.dataset.scanned = "true";
        try {
          const { label, score } = await classifyText(text);
          if (label === "phishing" && score >= THRESHOLD) {
            mark(emailBody, label, score);
          }
        } catch (e) {
          console.warn('PhishGuard email classification failed');
        }
        break;
      }
    }
  });
}

// Improved Outlook scanning with MutationObserver
function createOutlookObserver() {
  return new MutationObserver(async (mutations) => {
    for (const mutation of mutations) {
      if (mutation.type !== 'childList' || !mutation.addedNodes.length) continue;
      const emailBody = document.querySelector("[role='document']") || document.querySelector(".ReadingPane");
      if (emailBody && !emailBody.dataset.scanned) {
        const text = emailBody.innerText || "";
        if (text.trim().length < 40) continue;
        
        emailBody.dataset.scanned = "true";
        try {
          const { label, score } = await classifyText(text);
          if (label === "phishing" && score >= THRESHOLD) {
            mark(emailBody, label, score);
          }
        } catch (e) {
          console.warn('PhishGuard email classification failed');
        }
        break;
      }
    }
  });
}

// Initialize observers based on the current site
if (location.host.includes("mail.google.com")) {
  const gmailObserver = createGmailObserver();
  gmailObserver.observe(document.body, {
    childList: true,
    subtree: true
  });
}

if (location.host.includes("outlook.live.com")) {
  const outlookObserver = createOutlookObserver();
  outlookObserver.observe(document.body, {
    childList: true,
    subtree: true
  });
}
