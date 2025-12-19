// Background Service Worker - FreelanceFlow Time Tracker
// This is the brain of the extension - handles all time tracking logic

import { StorageManager } from '../lib/storage.js';
import { TimeTracker } from '../lib/time-tracker.js';
import { APIClient } from '../lib/api-client.js';
import { reminderScheduler } from './reminder-scheduler.js';

const storage = new StorageManager();
const tracker = new TimeTracker();
const api = new APIClient();

// State management
let currentSession = null;
let idleCheckInterval = null;
let syncInterval = null;

// Initialize extension
chrome.runtime.onInstalled.addListener(async (details) => {
  if (details.reason === 'install') {
    await storage.initialize();
    chrome.tabs.create({ url: 'options/options.html?welcome=true' });
  }

  // Initialize reminder scheduler
  await reminderScheduler.initialize();

  // Set up alarms for periodic tasks
  chrome.alarms.create('syncData', { periodInMinutes: 5 });
  chrome.alarms.create('checkIdle', { periodInMinutes: 1 });
});

// On browser startup
chrome.runtime.onStartup.addListener(async () => {
  console.log('🚀 FreelanceFlow starting up (browser restarted)');
  // Re-initialize reminder scheduler (critical for reminders to work after browser restart)
  await reminderScheduler.initialize();
});

// Track active tab changes
chrome.tabs.onActivated.addListener(async (activeInfo) => {
  const tab = await chrome.tabs.get(activeInfo.tabId);
  await handleTabChange(tab);
});

// Track tab URL changes
chrome.tabs.onUpdated.addListener(async (tabId, changeInfo, tab) => {
  if (changeInfo.status === 'complete' && tab.active) {
    await handleTabChange(tab);
  }
});

// Track window focus changes
chrome.windows.onFocusChanged.addListener(async (windowId) => {
  if (windowId === chrome.windows.WINDOW_ID_NONE) {
    // User switched away from Chrome
    await pauseTracking('window_unfocused');
  } else {
    const [tab] = await chrome.tabs.query({ active: true, windowId });
    if (tab) await handleTabChange(tab);
  }
});

// Handle idle detection
chrome.idle.onStateChanged.addListener(async (newState) => {
  const settings = await storage.get('settings');
  const idleThreshold = settings?.idleThreshold || 5; // minutes

  if (newState === 'idle' || newState === 'locked') {
    await pauseTracking('user_idle');
  } else if (newState === 'active') {
    const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
    if (tab) await handleTabChange(tab);
  }
});

// Handle alarms
chrome.alarms.onAlarm.addListener(async (alarm) => {
  if (alarm.name === 'syncData') {
    await syncToServer();
  } else if (alarm.name === 'checkIdle') {
    await checkIdleTime();
  }
});

// Listen for messages from popup/content scripts
chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  handleMessage(message, sender).then(sendResponse);
  return true; // Keep channel open for async response
});

// Core tracking logic
async function handleTabChange(tab) {
  if (!tab.url || tab.url.startsWith('chrome://')) return;

  const settings = await storage.get('settings');
  if (!settings?.trackingEnabled) return;

  // End previous session
  if (currentSession) {
    await endSession(currentSession);
  }

  // Start new session
  const project = await findProjectForUrl(tab.url);
  currentSession = {
    id: generateId(),
    url: tab.url,
    domain: new URL(tab.url).hostname,
    title: tab.title,
    projectId: project?.id || null,
    projectName: project?.name || 'Unassigned',
    startTime: Date.now(),
    endTime: null,
    duration: 0,
    isManual: false,
    isIdle: false
  };

  await storage.addTimeEntry(currentSession);
  await updateBadge(currentSession);
}

async function pauseTracking(reason) {
  if (currentSession) {
    currentSession.pauseReason = reason;
    await endSession(currentSession);
    currentSession = null;
  }
  await chrome.action.setBadgeText({ text: '' });
}

async function endSession(session) {
  if (!session.startTime) return;

  session.endTime = Date.now();
  session.duration = session.endTime - session.startTime;

  await storage.updateTimeEntry(session.id, session);

  // Update statistics
  await updateDailyStats(session);
}

async function updateDailyStats(session) {
  const today = new Date().toISOString().split('T')[0];
  const stats = await storage.get('dailyStats') || {};

  if (!stats[today]) {
    stats[today] = {
      totalTime: 0,
      activeTime: 0,
      idleTime: 0,
      sessions: 0,
      projects: {}
    };
  }

  stats[today].totalTime += session.duration;
  stats[today].sessions += 1;

  if (session.projectId) {
    if (!stats[today].projects[session.projectId]) {
      stats[today].projects[session.projectId] = {
        name: session.projectName,
        time: 0
      };
    }
    stats[today].projects[session.projectId].time += session.duration;
  }

  await storage.set('dailyStats', stats);
}

async function updateBadge(session) {
  if (!session) return;

  const elapsed = Math.floor((Date.now() - session.startTime) / 1000 / 60);
  const text = elapsed < 60 ? `${elapsed}m` : `${Math.floor(elapsed / 60)}h`;

  await chrome.action.setBadgeText({ text });
  await chrome.action.setBadgeBackgroundColor({ color: '#10b981' });
}

async function checkIdleTime() {
  const idleTime = await chrome.idle.queryState(300); // 5 minutes
  if (idleTime !== 'active' && currentSession) {
    await pauseTracking('idle_detected');
  }
}

async function syncToServer() {
  const user = await storage.get('user');
  if (!user?.token) return;

  const unsyncedEntries = await storage.getUnsyncedEntries();
  if (unsyncedEntries.length === 0) return;

  try {
    const response = await api.syncTimeEntries(unsyncedEntries, user.token);
    if (response.success) {
      await storage.markEntriesAsSynced(unsyncedEntries.map(e => e.id));
    }
  } catch (error) {
    console.error('Sync failed:', error);
  }
}

async function findProjectForUrl(url) {
  const projects = await storage.get('projects') || [];
  const domain = new URL(url).hostname;

  return projects.find(p =>
    p.urlPatterns?.some(pattern => domain.includes(pattern))
  );
}

async function handleMessage(message, sender) {
  const { action, data } = message;

  switch (action) {
    case 'startManualTracking':
      return await startManualTracking(data);

    case 'stopManualTracking':
      return await stopManualTracking();

    case 'getActiveSession':
      return { session: currentSession };

    case 'getStats':
      return await getStats(data.period);

    case 'generateReport':
      return await generateReport(data);

    case 'exportData':
      return await exportData(data.format);

    default:
      return { error: 'Unknown action' };
  }
}

async function startManualTracking(data) {
  if (currentSession) {
    await endSession(currentSession);
  }

  currentSession = {
    id: generateId(),
    url: data.url || 'Manual Entry',
    domain: 'manual',
    title: data.taskName,
    projectId: data.projectId,
    projectName: data.projectName,
    startTime: Date.now(),
    endTime: null,
    duration: 0,
    isManual: true,
    isIdle: false,
    notes: data.notes || ''
  };

  await storage.addTimeEntry(currentSession);
  return { success: true, session: currentSession };
}

async function stopManualTracking() {
  if (!currentSession) {
    return { error: 'No active session' };
  }

  await endSession(currentSession);
  const session = currentSession;
  currentSession = null;

  return { success: true, session };
}

async function getStats(period = 'today') {
  const stats = await storage.get('dailyStats') || {};
  const entries = await storage.getTimeEntries(period);

  return {
    stats,
    entries,
    totalTime: entries.reduce((sum, e) => sum + e.duration, 0),
    projectBreakdown: calculateProjectBreakdown(entries)
  };
}

function calculateProjectBreakdown(entries) {
  const breakdown = {};

  entries.forEach(entry => {
    const key = entry.projectId || 'unassigned';
    if (!breakdown[key]) {
      breakdown[key] = {
        name: entry.projectName || 'Unassigned',
        time: 0,
        sessions: 0
      };
    }
    breakdown[key].time += entry.duration;
    breakdown[key].sessions += 1;
  });

  return breakdown;
}

async function generateReport(data) {
  const user = await storage.get('user');
  if (!user?.token) {
    return { error: 'Not authenticated. Please log in again.' };
  }

  try {
    // Send request to backend (backend will query entries from database)
    const response = await api.generateReport({
      period: data.period || 'today',
      report_type: data.format || 'summary',
      project_ids: data.project_ids || null
    }, user.token);

    // Return the report content
    return {
      success: true,
      report: response.report,
      summary_stats: response.summary_stats
    };
  } catch (error) {
    console.error('Report generation failed:', error);
    return { error: error.message || 'Failed to generate report. Please try again.' };
  }
}

async function exportData(format) {
  const entries = await storage.getAllTimeEntries();

  if (format === 'csv') {
    return { data: convertToCSV(entries), format: 'csv' };
  } else if (format === 'json') {
    return { data: JSON.stringify(entries, null, 2), format: 'json' };
  }
}

function convertToCSV(entries) {
  const headers = ['Date', 'Project', 'Task', 'Duration (hours)', 'URL', 'Notes'];
  const rows = entries.map(e => [
    new Date(e.startTime).toISOString(),
    e.projectName || 'Unassigned',
    e.title || '',
    (e.duration / 1000 / 60 / 60).toFixed(2),
    e.url || '',
    e.notes || ''
  ]);

  return [headers, ...rows]
    .map(row => row.map(cell => `"${cell}"`).join(','))
    .join('\n');
}

function generateId() {
  return `${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
}

// Keep service worker alive
chrome.runtime.onConnect.addListener((port) => {
  // Connection from popup keeps worker alive
});

console.log('FreelanceFlow background worker initialized');
