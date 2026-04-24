/**
 * app.js — Main SPA controller.
 *
 * Responsibilities:
 *  - Global state management (AppState)
 *  - SPA router (Router)
 *  - API client (API)
 *  - UI utilities: toasts, loading, etc. (UI)
 *  - Application lifecycle (App)
 */

'use strict';

// =========================================================================
// Global State
// =========================================================================
const AppState = {
  currentPage:  'landing',
  repoReady:    false,
  repoName:     '',
  totalFiles:   0,
  totalChunks:  0,
  files:        [],
  messageCount: 0,
  sessionId:    'session-' + Math.random().toString(36).slice(2, 10),
  ingesting:    false,
};

// =========================================================================
// API Client
// =========================================================================
const API = {
  base: '',  // Same origin — FastAPI serves both

  async get(path) {
    const res = await fetch(this.base + path);
    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: res.statusText }));
      throw new Error(err.detail || `HTTP ${res.status}`);
    }
    return res.json();
  },

  async post(path, body) {
    const res = await fetch(this.base + path, {
      method:  'POST',
      headers: { 'Content-Type': 'application/json' },
      body:    JSON.stringify(body),
    });
    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: res.statusText }));
      throw new Error(err.detail || `HTTP ${res.status}`);
    }
    return res.json();
  },

  async del(path) {
    const res = await fetch(this.base + path, { method: 'DELETE' });
    if (!res.ok) {
      const err = await res.json().catch(() => ({ detail: res.statusText }));
      throw new Error(err.detail || `HTTP ${res.status}`);
    }
    return res.json();
  },
};

// =========================================================================
// Router
// =========================================================================
const Router = {
  go(page) {
    AppState.currentPage = page;
    App.renderPage(page);
    App.refreshSidebar();
  },
};

// =========================================================================
// UI Utilities
// =========================================================================
const UI = {
  toast(msg, type = 'info', duration = 4000) {
    const container = document.getElementById('toast-container');
    if (!container) return;

    const icons = { success: '✅', error: '❌', info: 'ℹ️' };
    const el = document.createElement('div');
    el.className = `toast ${type}`;
    el.innerHTML = `<span>${icons[type] || ''}</span><span>${msg}</span>`;
    container.appendChild(el);

    setTimeout(() => {
      el.style.animation = 'toast-out 0.3s ease forwards';
      setTimeout(() => el.remove(), 300);
    }, duration);
  },

  showDemo() {
    UI.toast('Demo mode: Enter a GitHub URL on the Upload page to get started!', 'info', 5000);
    Router.go('ingest');
  },
};

// =========================================================================
// Application
// =========================================================================
const App = {
  // -----------------------------------------------------------------------
  // Lifecycle
  // -----------------------------------------------------------------------

  async init() {
    // Remove initial loader
    const loader = document.getElementById('initial-loader');
    if (loader) {
      loader.classList.add('fade-out');
      setTimeout(() => loader.remove(), 500);
    }

    // Render shell
    document.getElementById('app').innerHTML = `
      <div id="app-layout">
        <div id="sidebar-slot"></div>
        <main id="main-content"></main>
      </div>
      <div id="toast-container"></div>
    `;

    // Check if a repo is already loaded
    try {
      const health = await API.get('/api/health');
      if (health.vector_store_loaded) {
        AppState.repoReady  = true;
        AppState.repoName   = health.repo_name || 'Loaded Repo';
        AppState.totalChunks = health.total_chunks;
        await this.loadFiles();
        Router.go('chat');
        UI.toast(`✅ Previous session restored: ${AppState.repoName}`, 'success');
        return;
      }
    } catch (_) {}

    // No repo — show landing
    this.refreshSidebar();
    this.renderPage('landing');
  },

  async loadFiles() {
    try {
      const data = await API.get('/api/files');
      AppState.files       = data.files || [];
      AppState.totalFiles  = data.total_files;
      AppState.totalChunks = data.total_chunks;
      AppState.repoName    = data.repo_name || AppState.repoName;
    } catch (_) {}
  },

  // -----------------------------------------------------------------------
  // Rendering
  // -----------------------------------------------------------------------

  refreshSidebar() {
    const slot = document.getElementById('sidebar-slot');
    if (!slot) return;
    slot.innerHTML = renderSidebar(AppState);  // from sidebar.js
  },

  renderPage(page) {
    const main = document.getElementById('main-content');
    if (!main) return;

    switch (page) {
      case 'landing':
        main.innerHTML = renderLanding();  // from landing.js
        break;

      case 'ingest':
        main.innerHTML = References.renderIngestPage();  // from references.js
        break;

      case 'chat':
        if (!AppState.repoReady) {
          UI.toast('Please ingest a repository first.', 'error');
          Router.go('ingest');
          return;
        }
        main.innerHTML = Chat.renderPage();   // from chat.js
        // Restore scroll
        setTimeout(() => {
          const mc = document.getElementById('messages-container');
          if (mc) mc.scrollTop = mc.scrollHeight;
        }, 50);
        break;

      case 'summaries':
        if (!AppState.repoReady) { Router.go('ingest'); return; }
        main.innerHTML = Summaries.renderSummariesPage();
        Summaries.loadSummaries();
        break;

      case 'analysis':
        if (!AppState.repoReady) { Router.go('ingest'); return; }
        main.innerHTML = Summaries.renderAnalysisPage();
        Summaries.loadAnalysis();
        break;

      default:
        main.innerHTML = renderLanding();
    }
  },

  // -----------------------------------------------------------------------
  // Actions
  // -----------------------------------------------------------------------

  async resetRepo() {
    if (!confirm('Reset the current repository? All indexed data and chat history will be cleared.')) return;

    try {
      await API.del('/api/reset');
      AppState.repoReady   = false;
      AppState.repoName    = '';
      AppState.totalFiles  = 0;
      AppState.totalChunks = 0;
      AppState.files       = [];
      AppState.messageCount = 0;
      Chat.messages = [];
      Summaries._repoSummary = null;
      Summaries._fileSummaries = {};
      Summaries._bugsData = null;
      Summaries._depsData = null;

      this.refreshSidebar();
      Router.go('ingest');
      UI.toast('Repository cleared. Ready for a new one!', 'info');
    } catch (err) {
      UI.toast('Reset failed: ' + err.message, 'error');
    }
  },
};

// =========================================================================
// Boot
// =========================================================================
document.addEventListener('DOMContentLoaded', () => {
  App.init();
});
