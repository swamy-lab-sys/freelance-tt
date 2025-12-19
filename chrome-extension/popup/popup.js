// Popup UI Controller - FreelanceFlow
import { StorageManager } from '../lib/storage.js';
import { TimeTracker } from '../lib/time-tracker.js';
import { APIClient } from '../lib/api-client.js';

const storage = new StorageManager();
const tracker = new TimeTracker();
const api = new APIClient();

// DOM Elements
let elements = {};

// State
let currentUser = null;
let currentSession = null;
let timerInterval = null;

// Initialize popup
document.addEventListener('DOMContentLoaded', async () => {
  cacheElements();
  attachEventListeners();
  await loadUserState();
});

function cacheElements() {
  elements = {
    loading: document.getElementById('loading'),
    authView: document.getElementById('auth-view'),
    appView: document.getElementById('app-view'),

    // Auth
    loginForm: document.getElementById('login-form'),
    registerForm: document.getElementById('register-form'),
    loginEmail: document.getElementById('login-email'),
    loginPassword: document.getElementById('login-password'),
    registerName: document.getElementById('register-name'),
    registerEmail: document.getElementById('register-email'),
    registerPassword: document.getElementById('register-password'),
    authError: document.getElementById('auth-error'),

    // User info
    userAvatar: document.getElementById('user-avatar'),
    userName: document.getElementById('user-name'),
    planBadge: document.getElementById('plan-badge'),

    // Session
    activeSession: document.getElementById('active-session'),
    sessionProject: document.getElementById('session-project'),
    sessionTask: document.getElementById('session-task'),
    sessionTimer: document.getElementById('session-timer'),
    stopBtn: document.getElementById('stop-btn'),

    // Manual tracking
    manualTrackingForm: document.getElementById('manual-tracking-form'),
    taskName: document.getElementById('task-name'),
    projectSelect: document.getElementById('project-select'),
    startBtn: document.getElementById('start-btn'),

    // Stats
    todayTime: document.getElementById('today-time'),
    todaySessions: document.getElementById('today-sessions'),
    projectBreakdown: document.getElementById('project-breakdown'),

    // Actions
    generateReportBtn: document.getElementById('generate-report-btn'),
    exportCSVBtn: document.getElementById('export-csv-btn'),
    viewHistoryBtn: document.getElementById('view-history-btn'),
    upgradeBtn: document.getElementById('upgrade-btn'),
    upgradeCTA: document.getElementById('upgrade-cta'),
    settingsBtn: document.getElementById('settings-btn'),

    // Modal
    reportModal: document.getElementById('report-modal'),
    modalClose: document.getElementById('modal-close'),
    reportContent: document.getElementById('report-content'),
    copyReportBtn: document.getElementById('copy-report-btn'),
    downloadPDFBtn: document.getElementById('download-pdf-btn')
  };
}

function attachEventListeners() {
  // Auth tabs
  document.querySelectorAll('.tab').forEach(tab => {
    tab.addEventListener('click', () => switchTab(tab.dataset.tab));
  });

  // Auth forms
  elements.loginForm.addEventListener('submit', handleLogin);
  elements.registerForm.addEventListener('submit', handleRegister);

  // Tracking
  elements.manualTrackingForm.addEventListener('submit', handleStartTracking);
  elements.stopBtn.addEventListener('click', handleStopTracking);

  // Actions
  elements.generateReportBtn.addEventListener('click', handleGenerateReport);
  elements.exportCSVBtn.addEventListener('click', handleExportCSV);
  elements.viewHistoryBtn.addEventListener('click', () => {
    chrome.tabs.create({ url: chrome.runtime.getURL('options/options.html?tab=history') });
  });
  elements.upgradeBtn.addEventListener('click', handleUpgrade);
  elements.settingsBtn.addEventListener('click', () => {
    chrome.tabs.create({ url: chrome.runtime.getURL('options/options.html') });
  });

  // Modal
  elements.modalClose.addEventListener('click', () => {
    elements.reportModal.classList.add('hidden');
  });
  elements.copyReportBtn.addEventListener('click', handleCopyReport);
  elements.downloadPDFBtn.addEventListener('click', handleDownloadPDF);
}

function switchTab(tab) {
  document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
  document.querySelector(`[data-tab="${tab}"]`).classList.add('active');

  if (tab === 'login') {
    elements.loginForm.classList.remove('hidden');
    elements.registerForm.classList.add('hidden');
  } else {
    elements.loginForm.classList.add('hidden');
    elements.registerForm.classList.remove('hidden');
  }
}

async function loadUserState() {
  try {
    currentUser = await storage.getUser();

    if (currentUser && currentUser.token) {
      // Verify token is still valid
      try {
        await api.verifyToken(currentUser.token);
        await showAppView();
      } catch (error) {
        // Token invalid, show login
        await storage.clearUser();
        showAuthView();
      }
    } else {
      showAuthView();
    }
  } catch (error) {
    console.error('Error loading user state:', error);
    showAuthView();
  } finally {
    elements.loading.style.display = 'none';
  }
}

function showAuthView() {
  elements.authView.classList.remove('hidden');
  elements.appView.classList.add('hidden');
}

async function showAppView() {
  elements.authView.classList.add('hidden');
  elements.appView.classList.remove('hidden');

  await loadUserProfile();
  await loadProjects();
  await loadStats();
  await checkActiveSession();

  // Start real-time updates
  startTimerUpdate();
}

async function loadUserProfile() {
  if (!currentUser) return;

  elements.userName.textContent = currentUser.name || currentUser.email;
  elements.userAvatar.textContent = (currentUser.name || currentUser.email)[0].toUpperCase();

  const subscription = await storage.getSubscription();
  if (subscription && subscription.plan === 'free') {
    elements.planBadge.textContent = 'Free Plan';
    elements.upgradeCTA.classList.remove('hidden');
  } else if (subscription && subscription.plan) {
    elements.planBadge.textContent = 'Pro';
    elements.planBadge.classList.add('pro');
    elements.upgradeCTA.classList.add('hidden');
  } else {
    // Default to free if subscription not found
    elements.planBadge.textContent = 'Free Plan';
    elements.upgradeCTA.classList.remove('hidden');
  }
}

async function loadProjects() {
  const projects = await storage.get('projects') || [];

  elements.projectSelect.innerHTML = '<option value="">Select Project</option>';

  if (projects.length === 0) {
    const option = document.createElement('option');
    option.value = 'default';
    option.textContent = 'Default Project';
    elements.projectSelect.appendChild(option);
  } else {
    projects.forEach(project => {
      const option = document.createElement('option');
      option.value = project.id;
      option.textContent = project.name;
      elements.projectSelect.appendChild(option);
    });
  }
}

async function loadStats() {
  const stats = await chrome.runtime.sendMessage({
    action: 'getStats',
    data: { period: 'today' }
  });

  const hasData = stats.totalTime > 0 || (stats.entries && stats.entries.length > 0);

  if (hasData) {
    // Show stats, hide empty state
    document.getElementById('empty-state').classList.add('hidden');

    if (stats.totalTime) {
      elements.todayTime.textContent = tracker.formatDuration(stats.totalTime, 'short');
    }

    elements.todaySessions.textContent = stats.entries?.length || 0;

    // Project breakdown
    elements.projectBreakdown.innerHTML = '';
    if (stats.projectBreakdown) {
      Object.values(stats.projectBreakdown).forEach(project => {
        const item = document.createElement('div');
        item.className = 'project-item';
        item.innerHTML = `
          <div class="project-name">${project.name}</div>
          <div class="project-time">${tracker.formatDuration(project.time, 'short')}</div>
        `;
        elements.projectBreakdown.appendChild(item);
      });
    }
  } else {
    // Show empty state, reset stats to zero
    document.getElementById('empty-state').classList.remove('hidden');
    elements.todayTime.textContent = '0h 0m';
    elements.todaySessions.textContent = '0';
    elements.projectBreakdown.innerHTML = '';
  }
}

async function checkActiveSession() {
  const response = await chrome.runtime.sendMessage({
    action: 'getActiveSession'
  });

  if (response.session) {
    currentSession = response.session;
    showActiveSession();
  } else {
    hideActiveSession();
  }
}

function showActiveSession() {
  elements.activeSession.classList.remove('hidden');
  elements.sessionProject.textContent = currentSession.projectName || 'Unassigned';
  elements.sessionTask.textContent = currentSession.title || 'Working...';
  updateTimer();
}

function hideActiveSession() {
  elements.activeSession.classList.add('hidden');
  currentSession = null;
  if (timerInterval) {
    clearInterval(timerInterval);
    timerInterval = null;
  }
}

function startTimerUpdate() {
  if (timerInterval) clearInterval(timerInterval);
  timerInterval = setInterval(async () => {
    await checkActiveSession();
    await loadStats();
  }, 1000);
}

function updateTimer() {
  if (!currentSession) return;

  const elapsed = Date.now() - currentSession.startTime;
  elements.sessionTimer.textContent = tracker.formatDuration(elapsed, 'hms');
}

async function handleLogin(e) {
  e.preventDefault();

  const email = elements.loginEmail.value;
  const password = elements.loginPassword.value;

  try {
    elements.authError.classList.add('hidden');
    elements.loginForm.querySelector('button').disabled = true;
    elements.loginForm.querySelector('button').textContent = 'Logging in...';

    const response = await api.login(email, password);

    // Store user data
    await storage.setUser({
      id: response.user.id,
      email: response.user.email,
      name: response.user.name,
      token: response.access_token
    });

    // Fetch and store subscription data
    try {
      const subscription = await api.getSubscription(response.access_token);
      await storage.updateSubscription(subscription);
    } catch (error) {
      console.error('Failed to fetch subscription:', error);
    }

    // Fetch and store projects
    try {
      const projects = await api.getProjects(response.access_token);
      await storage.set('projects', projects || []);
    } catch (error) {
      console.error('Failed to fetch projects:', error);
    }

    currentUser = await storage.getUser();
    await showAppView();

  } catch (error) {
    elements.authError.textContent = error.message || 'Login failed. Please try again.';
    elements.authError.classList.remove('hidden');
  } finally {
    elements.loginForm.querySelector('button').disabled = false;
    elements.loginForm.querySelector('button').textContent = 'Login';
  }
}

async function handleRegister(e) {
  e.preventDefault();

  const name = elements.registerName.value;
  const email = elements.registerEmail.value;
  const password = elements.registerPassword.value;

  try {
    elements.authError.classList.add('hidden');
    elements.registerForm.querySelector('button').disabled = true;
    elements.registerForm.querySelector('button').textContent = 'Creating account...';

    const response = await api.register(email, password, name);

    // Store user data
    await storage.setUser({
      id: response.user.id,
      email: response.user.email,
      name: response.user.name,
      token: response.access_token
    });

    // Fetch and store subscription data
    try {
      const subscription = await api.getSubscription(response.access_token);
      await storage.updateSubscription(subscription);
    } catch (error) {
      console.error('Failed to fetch subscription:', error);
    }

    // Fetch and store projects
    try {
      const projects = await api.getProjects(response.access_token);
      await storage.set('projects', projects || []);
    } catch (error) {
      console.error('Failed to fetch projects:', error);
    }

    currentUser = await storage.getUser();
    await showAppView();

  } catch (error) {
    elements.authError.textContent = error.message || 'Registration failed. Please try again.';
    elements.authError.classList.remove('hidden');
  } finally {
    elements.registerForm.querySelector('button').disabled = false;
    elements.registerForm.querySelector('button').textContent = 'Create Account';
  }
}

async function handleStartTracking(e) {
  e.preventDefault();

  const taskName = elements.taskName.value;
  const projectId = elements.projectSelect.value;

  if (!projectId) {
    showToast('Please select a project', 'warning');
    return;
  }

  // Check limits
  const canTrack = await storage.checkLimit('entries');
  if (!canTrack) {
    showToast('You\'ve reached your monthly tracking limit. Upgrade to continue tracking.', 'warning', 4000);
    return;
  }

  const projects = await storage.get('projects') || [];
  const project = projects.find(p => p.id === projectId) || { name: 'Default Project' };

  const response = await chrome.runtime.sendMessage({
    action: 'startManualTracking',
    data: {
      taskName,
      projectId,
      projectName: project.name,
      url: (await chrome.tabs.query({ active: true, currentWindow: true }))[0]?.url
    }
  });

  if (response.success) {
    currentSession = response.session;
    elements.taskName.value = '';
    showActiveSession();
  }
}

async function handleStopTracking() {
  const response = await chrome.runtime.sendMessage({
    action: 'stopManualTracking'
  });

  if (response.success) {
    hideActiveSession();
    await loadStats();
  }
}

async function handleGenerateReport() {
  // Check AI report limit
  const canGenerate = await storage.checkLimit('aiReports');
  if (!canGenerate) {
    showToast('You\'ve reached your monthly AI report limit. Upgrade to Pro for unlimited reports.', 'warning', 4000);
    return;
  }

  try {
    elements.generateReportBtn.disabled = true;
    elements.generateReportBtn.textContent = '⏳ Generating...';

    const response = await chrome.runtime.sendMessage({
      action: 'generateReport',
      data: {
        period: 'today',
        format: 'professional'  // Changed from 'client-ready' to match backend enum
      }
    });

    if (response.error) {
      showToast(response.error, 'error', 4000);
      return;
    }

    if (response.success && response.report) {
      await storage.incrementAIReportUsage();

      elements.reportContent.textContent = response.report;
      elements.reportModal.classList.remove('hidden');
      showToast('Report generated successfully!', 'success');
    } else {
      showToast('No report generated. Please ensure you have tracked time for today.', 'warning', 4000);
    }

  } catch (error) {
    console.error('Report generation error:', error);
    showToast('Failed to generate report: ' + error.message, 'error', 4000);
  } finally {
    elements.generateReportBtn.disabled = false;
    elements.generateReportBtn.textContent = '✨ Generate AI Report';
  }
}

async function handleExportCSV() {
  const response = await chrome.runtime.sendMessage({
    action: 'exportData',
    data: { format: 'csv' }
  });

  if (response.data) {
    downloadFile(response.data, `freelanceflow-export-${Date.now()}.csv`, 'text/csv');
  }
}

async function handleCopyReport() {
  const text = elements.reportContent.textContent;
  await navigator.clipboard.writeText(text);

  showToast('Report copied to clipboard!', 'success');

  const btn = elements.copyReportBtn;
  const originalText = btn.textContent;
  btn.textContent = '✓ Copied!';
  setTimeout(() => {
    btn.textContent = originalText;
  }, 2000);
}

async function handleDownloadPDF() {
  const canExport = await storage.checkLimit('pdfExport');
  if (!canExport) {
    showToast('PDF export is a Pro feature. Upgrade to unlock.', 'info', 4000);
    return;
  }

  // This would call the backend API to generate PDF
  showToast('PDF download coming soon! Use Copy to Clipboard for now.', 'info');
}

async function handleUpgrade() {
  // Open checkout page
  chrome.tabs.create({
    url: 'https://freelanceflow.app/pricing'
  });
}

// Toast Notification System
function showToast(message, type = 'info', duration = 3000) {
  const container = document.getElementById('toast-container') || createToastContainer();

  const toast = document.createElement('div');
  toast.className = `toast toast-${type}`;

  const icons = {
    success: '✅',
    error: '❌',
    info: 'ℹ️',
    warning: '⚠️'
  };

  toast.innerHTML = `
    <span class="toast-icon">${icons[type]}</span>
    <span class="toast-message">${message}</span>
    <button class="toast-close">×</button>
  `;

  container.appendChild(toast);

  // Close button
  toast.querySelector('.toast-close').addEventListener('click', () => {
    toast.remove();
  });

  // Auto remove
  setTimeout(() => {
    toast.style.animation = 'slideIn 0.3s ease-out reverse';
    setTimeout(() => toast.remove(), 300);
  }, duration);
}

function createToastContainer() {
  const container = document.createElement('div');
  container.id = 'toast-container';
  container.className = 'toast-container';
  document.body.appendChild(container);
  return container;
}

function downloadFile(content, filename, type) {
  const blob = new Blob([content], { type });
  const url = URL.createObjectURL(blob);
  const a = document.createElement('a');
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);
}

// Keep connection alive with background worker
chrome.runtime.connect({ name: 'popup' });
