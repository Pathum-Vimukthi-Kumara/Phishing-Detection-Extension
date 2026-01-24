// Get saved stats and settings
document.addEventListener('DOMContentLoaded', function() {
    // Load stats
    chrome.storage.local.get({
        urlsScanned: 0,
        threatsBlocked: 0,
        emailsScanned: 0,
        settings: {
            enableUrlCheck: true,
            enableEmailCheck: true,
            showNotifications: true
        }
    }, function(data) {
        // Update stats
        const urlsEl = document.getElementById('urlsScanned');
        const threatsEl = document.getElementById('threatsBlocked');
        const emailsEl = document.getElementById('emailsScanned');
        const urlCheckEl = document.getElementById('enableUrlCheck');
        const emailCheckEl = document.getElementById('enableEmailCheck');
        const notificationsEl = document.getElementById('showNotifications');
        
        if (urlsEl) urlsEl.textContent = data.urlsScanned;
        if (threatsEl) threatsEl.textContent = data.threatsBlocked;
        if (emailsEl) emailsEl.textContent = data.emailsScanned;
        if (urlCheckEl) urlCheckEl.checked = data.settings.enableUrlCheck;
        if (emailCheckEl) emailCheckEl.checked = data.settings.enableEmailCheck;
        if (notificationsEl) notificationsEl.checked = data.settings.showNotifications;
    });
});

// Save settings when changed
document.querySelectorAll('input[type="checkbox"]').forEach(checkbox => {
    checkbox.addEventListener('change', function() {
        const urlCheckEl = document.getElementById('enableUrlCheck');
        const emailCheckEl = document.getElementById('enableEmailCheck');
        const notificationsEl = document.getElementById('showNotifications');
        
        if (!urlCheckEl || !emailCheckEl || !notificationsEl) return;
        
        const settings = {
            enableUrlCheck: urlCheckEl.checked,
            enableEmailCheck: emailCheckEl.checked,
            showNotifications: notificationsEl.checked
        };

        chrome.storage.local.set({ settings: settings }, function() {
            // Notify background script of settings change
            chrome.runtime.sendMessage({ type: 'settingsUpdated', settings: settings })
                .catch(error => {
                    // Log error but don't disrupt the user - settings are still saved
                    console.warn('Failed to notify background script:', error);
                });
        });
    });
});
