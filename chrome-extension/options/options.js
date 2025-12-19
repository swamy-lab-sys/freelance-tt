// Options Page Controller - FreelanceFlow
import { StorageManager } from '../lib/storage.js';
import { TimeTracker } from '../lib/time-tracker.js';
import { APIClient } from '../lib/api-client.js';

const storage = new StorageManager();
const tracker = new TimeTracker();
const api = new APIClient();

let currentUser = null;
let currentProject = null;

// Initialize
document.addEventListener('DOMContentLoaded', async () => {
  await loadUser();
  setupNavigation();
  setupEventListeners();
  await loadDashboard();

  // Check for welcome param
  const params = new URLSearchParams(window.location.search);
  if (params.get('welcome')) {
    showWelcomeMessage();
  }

  // Check for specific tab
  const tab = params.get('tab');
  if (tab) {
    switchTab(tab);
  }
});

async function loadUser() {
  currentUser = await storage.getUser();

  if (!currentUser) {
    window.location.href = chrome.runtime.getURL('popup/popup.html');
    return;
  }

  // Update sidebar user info
  document.getElementById('sidebar-name').textContent = currentUser.name || currentUser.email;
  document.getElementById('sidebar-avatar').textContent = (currentUser.name || currentUser.email)[0].toUpperCase();

  const subscription = await storage.getSubscription();
  const planBadge = document.getElementById('sidebar-plan');
  planBadge.textContent = subscription.plan === 'free' ? 'Free Plan' : 'Pro';
  if (subscription.plan !== 'free') {
    planBadge.style.background = 'var(--primary)';
    planBadge.style.color = 'white';
  }
}

function setupNavigation() {
  document.querySelectorAll('.nav-item').forEach(item => {
    item.addEventListener('click', () => {
      const tab = item.dataset.tab;
      switchTab(tab);
    });
  });
}

function switchTab(tabName) {
  // Update nav
  document.querySelectorAll('.nav-item').forEach(item => {
    item.classList.toggle('active', item.dataset.tab === tabName);
  });

  // Update content
  document.querySelectorAll('.tab-content').forEach(content => {
    content.classList.toggle('active', content.dataset.tab === tabName);
  });

  // Load tab content
  switch (tabName) {
    case 'dashboard':
      loadDashboard();
      break;
    case 'projects':
      loadProjects();
      break;
    case 'history':
      loadHistory();
      break;
    case 'reports':
      loadReports();
      break;
    case 'settings':
      loadSettings();
      break;
    case 'billing':
      loadBilling();
      break;
  }
}

function setupEventListeners() {
  // Logout
  document.getElementById('logout-btn').addEventListener('click', handleLogout);

  // Projects
  document.getElementById('add-project-btn').addEventListener('click', () => {
    currentProject = null;
    showProjectModal();
  });
  document.getElementById('cancel-project-btn').addEventListener('click', hideProjectModal);
  document.getElementById('project-form').addEventListener('submit', handleSaveProject);

  // History
  document.getElementById('history-filter').addEventListener('change', loadHistory);
  document.getElementById('export-history-btn').addEventListener('click', exportHistory);

  // Reports
  document.getElementById('new-report-btn').addEventListener('click', handleGenerateReport);
  document.getElementById('report-form').addEventListener('submit', handleGenerateReport);

  // Settings
  document.getElementById('settings-form').addEventListener('submit', handleSaveSettings);

  // Billing
  document.getElementById('upgrade-monthly-btn')?.addEventListener('click', () => handleUpgrade('monthly'));
  document.getElementById('upgrade-lifetime-btn')?.addEventListener('click', () => handleUpgrade('lifetime'));
}

async function loadDashboard() {
  // Load stats
  const weekEntries = await storage.getTimeEntries('week');
  const monthEntries = await storage.getTimeEntries('month');
  const allEntries = await storage.getAllTimeEntries();

  const weekTotal = weekEntries.reduce((sum, e) => sum + e.duration, 0);
  const monthTotal = monthEntries.reduce((sum, e) => sum + e.duration, 0);
  const allTotal = allEntries.reduce((sum, e) => sum + e.duration, 0);

  document.getElementById('week-total').textContent = tracker.formatDuration(weekTotal, 'short');
  document.getElementById('month-total').textContent = tracker.formatDuration(monthTotal, 'short');
  document.getElementById('alltime-total').textContent = tracker.formatDuration(allTotal, 'short');

  // Recent activity
  const recentEntries = allEntries.slice(-5).reverse();
  const recentActivity = document.getElementById('recent-activity');
  recentActivity.innerHTML = '';

  if (recentEntries.length === 0) {
    recentActivity.innerHTML = '<div class="empty-state">No activity yet. Start tracking!</div>';
  } else {
    recentEntries.forEach(entry => {
      const div = document.createElement('div');
      div.className = 'project-item';
      div.innerHTML = `
        <div>
          <div class="project-name">${entry.title || entry.url}</div>
          <div class="project-client">${entry.projectName || 'Unassigned'}</div>
        </div>
        <div class="project-time">${tracker.formatDuration(entry.duration, 'short')}</div>
      `;
      recentActivity.appendChild(div);
    });
  }

  // Top projects
  const projectGroups = tracker.groupByProject(monthEntries);
  const topProjects = document.getElementById('top-projects');
  topProjects.innerHTML = '';

  if (projectGroups.length === 0) {
    topProjects.innerHTML = '<div class="empty-state">No projects yet.</div>';
  } else {
    projectGroups.slice(0, 5).forEach(project => {
      const div = document.createElement('div');
      div.className = 'project-item';
      div.innerHTML = `
        <div>
          <div class="project-name">${project.projectName}</div>
          <div class="project-client">${project.totalSessions} sessions</div>
        </div>
        <div class="project-time">${tracker.formatDuration(project.totalDuration, 'short')}</div>
      `;
      topProjects.appendChild(div);
    });
  }
}

async function loadProjects() {
  const projects = await storage.get('projects') || [];
  const projectsList = document.getElementById('projects-list');
  projectsList.innerHTML = '';

  if (projects.length === 0) {
    projectsList.innerHTML = `
      <div class="empty-state">
        <div class="empty-state-icon">📁</div>
        <h3>No projects yet</h3>
        <p>Create your first project to start organizing your time</p>
      </div>
    `;
    return;
  }

  // Get time entries to calculate stats
  const entries = await storage.getAllTimeEntries();

  projects.forEach(project => {
    const projectEntries = entries.filter(e => e.projectId === project.id);
    const totalTime = projectEntries.reduce((sum, e) => sum + e.duration, 0);

    const card = document.createElement('div');
    card.className = 'project-card';
    card.style.borderLeftColor = project.color || '#10b981';
    card.innerHTML = `
      <div class="project-header">
        <div>
          <div class="project-name">${project.name}</div>
          <div class="project-client">${project.clientName || 'No client'}</div>
        </div>
        <button class="project-menu" data-id="${project.id}">⋮</button>
      </div>
      <div class="project-stats">
        <div class="project-stat">
          <div class="project-stat-value">${tracker.formatDuration(totalTime, 'short')}</div>
          <div class="project-stat-label">Total Time</div>
        </div>
        <div class="project-stat">
          <div class="project-stat-value">${projectEntries.length}</div>
          <div class="project-stat-label">Sessions</div>
        </div>
      </div>
    `;

    // Add event listeners
    card.querySelector('.project-menu').addEventListener('click', (e) => {
      e.stopPropagation();
      showProjectMenu(project);
    });

    projectsList.appendChild(card);
  });
}

function showProjectMenu(project) {
  const menu = confirm(`Edit or Delete "${project.name}"?\n\nOK = Edit, Cancel = Delete`);
  if (menu) {
    currentProject = project;
    showProjectModal();
  } else {
    if (confirm('Are you sure you want to delete this project?')) {
      deleteProject(project.id);
    }
  }
}

function showProjectModal() {
  const modal = document.getElementById('project-modal');
  const form = document.getElementById('project-form');

  if (currentProject) {
    document.getElementById('project-modal-title').textContent = 'Edit Project';
    document.getElementById('project-name').value = currentProject.name;
    document.getElementById('project-client').value = currentProject.clientName || '';
    document.getElementById('project-rate').value = currentProject.hourlyRate || '';
    document.getElementById('project-color').value = currentProject.color || '#10b981';
    document.getElementById('project-urls').value = currentProject.urlPatterns?.join('\n') || '';
  } else {
    document.getElementById('project-modal-title').textContent = 'New Project';
    form.reset();
  }

  modal.classList.remove('hidden');
}

function hideProjectModal() {
  document.getElementById('project-modal').classList.add('hidden');
  currentProject = null;
}

async function handleSaveProject(e) {
  e.preventDefault();

  const projectData = {
    name: document.getElementById('project-name').value,
    clientName: document.getElementById('project-client').value,
    hourlyRate: parseFloat(document.getElementById('project-rate').value) || 0,
    color: document.getElementById('project-color').value,
    urlPatterns: document.getElementById('project-urls').value
      .split('\n')
      .map(url => url.trim())
      .filter(url => url)
  };

  if (currentProject) {
    await storage.updateProject(currentProject.id, projectData);
  } else {
    // Check limit
    const canAdd = await storage.checkLimit('projects');
    if (!canAdd) {
      alert('You\'ve reached the project limit. Upgrade to Pro for unlimited projects.');
      return;
    }
    await storage.addProject(projectData);
  }

  hideProjectModal();
  await loadProjects();
}

async function deleteProject(id) {
  await storage.deleteProject(id);
  await loadProjects();
}

async function loadHistory() {
  const filter = document.getElementById('history-filter').value;
  const entries = await storage.getTimeEntries(filter);
  const tbody = document.getElementById('history-tbody');
  tbody.innerHTML = '';

  if (entries.length === 0) {
    tbody.innerHTML = '<tr><td colspan="5" style="text-align: center; padding: 32px;">No entries found</td></tr>';
    return;
  }

  entries.reverse().forEach(entry => {
    const row = document.createElement('tr');
    row.innerHTML = `
      <td>${new Date(entry.startTime).toLocaleString()}</td>
      <td>${entry.projectName || 'Unassigned'}</td>
      <td>${entry.title || entry.url || 'No description'}</td>
      <td>${tracker.formatDuration(entry.duration, 'short')}</td>
      <td class="history-actions">
        <button class="icon-btn" onclick="deleteEntry('${entry.id}')" title="Delete">🗑️</button>
      </td>
    `;
    tbody.appendChild(row);
  });
}

window.deleteEntry = async function(id) {
  if (confirm('Delete this time entry?')) {
    await storage.deleteTimeEntry(id);
    await loadHistory();
    await loadDashboard();
  }
};

async function exportHistory() {
  const filter = document.getElementById('history-filter').value;
  const entries = await storage.getTimeEntries(filter);

  // Convert to CSV
  const headers = ['Date', 'Project', 'Task', 'Duration (hours)', 'URL'];
  const rows = entries.map(e => [
    new Date(e.startTime).toISOString(),
    e.projectName || 'Unassigned',
    e.title || '',
    tracker.formatDuration(e.duration, 'decimal'),
    e.url || ''
  ]);

  const csv = [headers, ...rows]
    .map(row => row.map(cell => `"${cell}"`).join(','))
    .join('\n');

  downloadFile(csv, `freelanceflow-history-${filter}-${Date.now()}.csv`, 'text/csv');
}

async function loadReports() {
  const reportsList = document.getElementById('reports-list');
  reportsList.innerHTML = '<div class="empty-state">AI report generation will be available in the full version</div>';
}

async function handleGenerateReport(e) {
  e.preventDefault();
  alert('Generating report... This feature connects to your backend API.');
}

async function loadSettings() {
  const settings = await storage.get('settings');

  document.getElementById('setting-auto-track').checked = settings.trackingEnabled;
  document.getElementById('setting-idle-time').value = settings.idleThreshold;
  document.getElementById('setting-work-hours').checked = settings.trackOnlyWorkHours;
  document.getElementById('setting-work-start').value = settings.workHoursStart;
  document.getElementById('setting-work-end').value = settings.workHoursEnd;
}

async function handleSaveSettings(e) {
  e.preventDefault();

  const settings = {
    trackingEnabled: document.getElementById('setting-auto-track').checked,
    idleThreshold: parseInt(document.getElementById('setting-idle-time').value),
    trackOnlyWorkHours: document.getElementById('setting-work-hours').checked,
    workHoursStart: document.getElementById('setting-work-start').value,
    workHoursEnd: document.getElementById('setting-work-end').value
  };

  await storage.set('settings', settings);
  alert('Settings saved successfully!');
}

async function loadBilling() {
  const subscription = await storage.getSubscription();

  // Update UI based on subscription
  if (subscription.plan !== 'free') {
    document.querySelector('.pricing-card:first-child .btn').textContent = 'Downgrade to Free';
  }
}

async function handleUpgrade(plan) {
  try {
    const response = await api.createCheckoutSession(
      plan === 'monthly' ? 'price_monthly' : 'price_lifetime',
      currentUser.token
    );

    if (response.checkout_url) {
      window.open(response.checkout_url, '_blank');
    }
  } catch (error) {
    alert('Failed to start checkout: ' + error.message);
  }
}

async function handleLogout() {
  if (confirm('Are you sure you want to logout?')) {
    await storage.clearUser();
    window.location.href = chrome.runtime.getURL('popup/popup.html');
  }
}

function showWelcomeMessage() {
  alert('Welcome to FreelanceFlow! 🎉\n\nYour time tracker is ready. Start tracking by clicking the extension icon.');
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
