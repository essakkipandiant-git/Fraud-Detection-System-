// ========================================
// Neural Nexus — SPA Controller
// Landing + Auth + Dashboard + Analyze + History
// ========================================

(function () {
  'use strict';

  const API_BASE = '';

  // ========================================
  // STATE
  // ========================================
  let authToken = localStorage.getItem('nn_token') || null;
  let currentUser = null;
  let currentView = 'landing';

  // ========================================
  // UTILITIES
  // ========================================
  function $(id) { return document.getElementById(id); }
  function qs(sel) { return document.querySelector(sel); }
  function qsa(sel) { return document.querySelectorAll(sel); }

  async function api(endpoint, options = {}) {
    const headers = { 'Content-Type': 'application/json' };
    if (authToken) headers['Authorization'] = 'Bearer ' + authToken;
    const res = await fetch(API_BASE + endpoint, { ...options, headers: { ...headers, ...(options.headers || {}) } });
    const data = await res.json();
    if (!res.ok) throw new Error(data.error || 'Request failed');
    return data;
  }

  function showToast(message, type) {
    type = type || 'info';
    var container = $('toast-container');
    var toast = document.createElement('div');
    toast.className = 'toast ' + type;
    toast.textContent = message;
    container.appendChild(toast);
    setTimeout(function () {
      toast.style.opacity = '0';
      toast.style.transform = 'translateX(40px)';
      toast.style.transition = 'all 0.3s ease';
      setTimeout(function () { toast.remove(); }, 300);
    }, 3500);
  }

  function formatCurrency(amount, currency) {
    var symbols = { INR: '₹', USD: '$', EUR: '€', GBP: '£' };
    return (symbols[currency] || '') + Number(amount).toLocaleString('en-IN', { maximumFractionDigits: 2 });
  }

  // ========================================
  // ROUTER
  // ========================================
  function navigateTo(viewName) {
    currentView = viewName;

    // Hide all views
    qsa('.view').forEach(function (v) { v.classList.remove('active'); });

    // Show target
    var target = $('view-' + viewName);
    if (target) target.classList.add('active');

    // Body background based on view
    if (viewName === 'landing') {
      
    } else {
      
    }

    // Scroll to top
    window.scrollTo(0, 0);

    // Load data
    if (viewName === 'dashboard') loadDashboard();
    if (viewName === 'history') loadHistory();

    // Update all nav links
    qsa('.nav-links a').forEach(function (a) { a.classList.remove('active'); });
    qsa('.nav-links a[data-view="' + viewName + '"]').forEach(function (a) { a.classList.add('active'); });
  }

  function initAuth() {
    if (authToken) {
      api('/api/auth/me')
        .then(function (data) {
          currentUser = data.user;
          showLoggedInUI();
          navigateTo('dashboard');
        })
        .catch(function () {
          authToken = null;
          localStorage.removeItem('nn_token');
          navigateTo('landing');
        });
    } else {
      navigateTo('landing');
    }
  }

  function showLoggedInUI() {
    // Update all nav-user areas
    var names = ['nav-username', 'nav-username-2', 'nav-username-3'];
    var avatars = ['nav-avatar', 'nav-avatar-2', 'nav-avatar-3'];
    var initial = currentUser.username.charAt(0).toUpperCase();

    names.forEach(function (id) {
      var el = $(id);
      if (el) el.textContent = currentUser.username;
    });
    avatars.forEach(function (id) {
      var el = $(id);
      if (el) el.textContent = initial;
    });

    if ($('dashboard-greeting')) {
      $('dashboard-greeting').textContent = 'Welcome, ' + currentUser.username;
    }
  }

  function logout() {
    authToken = null;
    currentUser = null;
    localStorage.removeItem('nn_token');
    navigateTo('landing');
    showToast('Logged out successfully', 'info');
  }

  // ========================================
  // LANDING PAGE
  // ========================================
    // ========================================
  // THEME
  // ========================================
  function initTheme() {
    var savedTheme = localStorage.getItem('nn_theme') || 'light';
    document.documentElement.setAttribute('data-theme', savedTheme);
    updateThemeIcons(savedTheme);

    // Attach click to ALL theme toggle buttons
    qsa('.theme-toggle-btn').forEach(function(toggleBtn) {
      toggleBtn.addEventListener('click', function() {
        var current = document.documentElement.getAttribute('data-theme');
        var newTheme = current === 'dark' ? 'light' : 'dark';
        document.documentElement.setAttribute('data-theme', newTheme);
        localStorage.setItem('nn_theme', newTheme);
        updateThemeIcons(newTheme);
        if (currentView === 'dashboard') loadDashboard();
      });
    });
  }

  function updateThemeIcons(theme) {
    var sunIcon = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="5"/><line x1="12" y1="1" x2="12" y2="3"/><line x1="12" y1="21" x2="12" y2="23"/><line x1="4.22" y1="4.22" x2="5.64" y2="5.64"/><line x1="18.36" y1="18.36" x2="19.78" y2="19.78"/><line x1="1" y1="12" x2="3" y2="12"/><line x1="21" y1="12" x2="23" y2="12"/><line x1="4.22" y1="19.78" x2="5.64" y2="18.36"/><line x1="18.36" y1="5.64" x2="19.78" y2="4.22"/></svg>';
    var moonIcon = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 12.79A9 9 0 1 1 11.21 3 7 7 0 0 0 21 12.79z"/></svg>';
    qsa('.theme-toggle-btn').forEach(function(btn) {
      btn.innerHTML = theme === 'dark' ? sunIcon : moonIcon;
      btn.title = theme === 'dark' ? 'Switch to Light Mode' : 'Switch to Dark Mode';
    });
  }

  function initLanding() {
    // Scroll fade-in animations
    var animElements = qsa('.anim-fade-up');
    var observer = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (entry.isIntersecting) {
          entry.target.classList.add('visible');
          observer.unobserve(entry.target);
        }
      });
    }, { threshold: 0.1, rootMargin: '0px 0px -40px 0px' });

    animElements.forEach(function (el) { observer.observe(el); });

    // Landing nav scroll effect
    var landingNav = $('landing-nav');
    if (landingNav) {
      window.addEventListener('scroll', function () {
        if (currentView === 'landing') {
          if (window.scrollY > 10) landingNav.classList.add('scrolled');
          else landingNav.classList.remove('scrolled');
        }
      });
    }

    // Smooth scroll for landing links
    qsa('.landing-links a[href^="#"]').forEach(function (link) {
      link.addEventListener('click', function (e) {
        var target = document.querySelector(this.getAttribute('href'));
        if (target) {
          e.preventDefault();
          target.scrollIntoView({ behavior: 'smooth' });
          // Close mobile menu
          var ll = $('landing-links');
          if (ll) ll.classList.remove('active');
        }
      });
    });

    // Landing buttons → auth
    var loginBtns = ['landing-login-btn'];
    var signupBtns = ['landing-signup-btn', 'hero-get-started', 'team-cta-btn'];

    loginBtns.forEach(function (id) {
      var el = $(id);
      if (el) el.addEventListener('click', function () {
        navigateTo('auth');
        // Ensure login tab is active
        if ($('tab-login')) { $('tab-login').click(); }
      });
    });

    signupBtns.forEach(function (id) {
      var el = $(id);
      if (el) el.addEventListener('click', function () {
        navigateTo('auth');
        // Ensure signup tab is active
        if ($('tab-signup')) { $('tab-signup').click(); }
      });
    });

    // Back to home from auth
    var backHome = $('auth-back-home');
    var backLogo = $('auth-back-logo');
    if (backHome) backHome.addEventListener('click', function () { navigateTo('landing'); });
    if (backLogo) backLogo.addEventListener('click', function (e) { e.preventDefault(); navigateTo('landing'); });

    // Mobile toggle for landing
    var mt = $('mobile-toggle-landing');
    if (mt) {
      mt.addEventListener('click', function () {
        var ll = $('landing-links');
        if (ll) ll.classList.toggle('active');
      });
    }
  }

  // ========================================
  // AUTH
  // ========================================
  function initAuthForms() {
    $('tab-login').addEventListener('click', function () {
      $('tab-login').classList.add('active');
      $('tab-signup').classList.remove('active');
      $('form-login').style.display = 'flex';
      $('form-signup').style.display = 'none';
      hideAuthMessages();
    });

    $('tab-signup').addEventListener('click', function () {
      $('tab-signup').classList.add('active');
      $('tab-login').classList.remove('active');
      $('form-signup').style.display = 'flex';
      $('form-login').style.display = 'none';
      hideAuthMessages();
    });

    $('form-login').addEventListener('submit', async function (e) {
      e.preventDefault();
      hideAuthMessages();
      var btn = $('btn-login');
      btn.disabled = true;
      btn.innerHTML = '<span class="spinner"></span> Logging in...';
      try {
        var data = await api('/api/auth/login', {
          method: 'POST',
          body: JSON.stringify({
            username: $('login-username').value,
            password: $('login-password').value
          })
        });
        authToken = data.token;
        currentUser = data.user;
        localStorage.setItem('nn_token', authToken);
        showLoggedInUI();
        navigateTo('dashboard');
        showToast('Welcome back, ' + currentUser.username + '!', 'success');
      } catch (err) {
        showAuthError(err.message);
      } finally {
        btn.disabled = false;
        btn.textContent = 'Login';
      }
    });

    $('form-signup').addEventListener('submit', async function (e) {
      e.preventDefault();
      hideAuthMessages();
      var btn = $('btn-signup');
      btn.disabled = true;
      btn.innerHTML = '<span class="spinner"></span> Creating account...';
      try {
        var data = await api('/api/auth/signup', {
          method: 'POST',
          body: JSON.stringify({
            username: $('signup-username').value,
            email: $('signup-email').value,
            password: $('signup-password').value
          })
        });
        authToken = data.token;
        currentUser = data.user;
        localStorage.setItem('nn_token', authToken);
        showLoggedInUI();
        navigateTo('dashboard');
        showToast('Account created! Welcome, ' + currentUser.username, 'success');
      } catch (err) {
        showAuthError(err.message);
      } finally {
        btn.disabled = false;
        btn.textContent = 'Create Account';
      }
    });

    // Logout buttons
    ['btn-logout', 'btn-logout-2', 'btn-logout-3'].forEach(function (id) {
      var el = $(id);
      if (el) el.addEventListener('click', logout);
    });
  }

  function showAuthError(msg) {
    var el = $('auth-error');
    el.textContent = msg;
    el.classList.add('visible');
  }

  function hideAuthMessages() {
    $('auth-error').classList.remove('visible');
    $('auth-success').classList.remove('visible');
  }

  // ========================================
  // DASHBOARD
  // ========================================
  async function loadDashboard() {
    try {
      var data = await api('/api/dashboard');
      $('stat-total').textContent = data.total_transactions;
      $('stat-safe').textContent = data.risk_distribution.Low || 0;
      $('stat-avg-risk').textContent = data.avg_risk_score || 0;
      $('stat-alerts').textContent = data.risk_distribution.High || 0;
      updateGauge(data.avg_risk_score || 0);
      drawRiskDistribution(data.risk_distribution);
      drawTrendChart(data.risk_trend || []);
      renderAlerts(data.recent_alerts || []);
    } catch (err) {
      console.error('Dashboard load error:', err);
    }
  }

  function updateGauge(score) {
    var fill = $('gauge-fill');
    var valueEl = $('gauge-value');
    if (!fill || !valueEl) return;
    var circumference = 2 * Math.PI * 80;
    var offset = circumference - (score / 100) * circumference;
    fill.style.strokeDashoffset = offset;
    var color;
    if (score <= 30) color = '#22c55e';
    else if (score <= 70) color = '#f59e0b';
    else color = '#ef4444';
    fill.style.stroke = color;
    valueEl.style.color = color;
    valueEl.textContent = Math.round(score);
  }

  function drawRiskDistribution(dist) {
    var canvas = $('canvas-risk-dist');
    if (!canvas) return;
    var ctx = canvas.getContext('2d');
    var dpr = window.devicePixelRatio || 1;
    var rect = canvas.parentElement.getBoundingClientRect();
    canvas.width = rect.width * dpr;
    canvas.height = rect.height * dpr;
    ctx.scale(dpr, dpr);
    canvas.style.width = rect.width + 'px';
    canvas.style.height = rect.height + 'px';
    var w = rect.width, h = rect.height;
    ctx.clearRect(0, 0, w, h);

    var low = dist.Low || 0, med = dist.Medium || 0, high = dist.High || 0;
    var total = low + med + high;

    if (total === 0) {
      ctx.fillStyle = '#475569';
      ctx.font = '500 14px Inter, sans-serif';
      ctx.textAlign = 'center';
      ctx.fillText('No data yet', w / 2, h / 2);
      return;
    }

    var cx = w / 2, cy = h / 2 - 10;
    var r = Math.min(w, h) / 2 - 30;
    var slices = [
      { value: low, color: '#22c55e', label: 'Low' },
      { value: med, color: '#f59e0b', label: 'Medium' },
      { value: high, color: '#ef4444', label: 'High' }
    ];
    var startAngle = -Math.PI / 2;
    slices.forEach(function (slice) {
      if (slice.value === 0) return;
      var sliceAngle = (slice.value / total) * 2 * Math.PI;
      ctx.beginPath();
      ctx.arc(cx, cy, r, startAngle, startAngle + sliceAngle);
      ctx.arc(cx, cy, r * 0.55, startAngle + sliceAngle, startAngle, true);
      ctx.closePath();
      ctx.fillStyle = slice.color;
      ctx.fill();
      startAngle += sliceAngle;
    });
    ctx.fillStyle = document.documentElement.getAttribute('data-theme') === 'dark' ? '#f1f5f9' : '#0f172a';
    ctx.font = '800 24px Inter, sans-serif';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.fillText(total, cx, cy - 4);
    ctx.fillStyle = '#64748b';
    ctx.font = '500 11px Inter, sans-serif';
    ctx.fillText('TOTAL', cx, cy + 16);

    var legendY = h - 16;
    var legendItems = slices.filter(function (s) { return s.value > 0; });
    var legendWidth = legendItems.length * 90;
    var lx = cx - legendWidth / 2 + 10;
    legendItems.forEach(function (slice) {
      ctx.fillStyle = slice.color;
      ctx.beginPath();
      ctx.arc(lx, legendY, 4, 0, Math.PI * 2);
      ctx.fill();
      ctx.fillStyle = '#94a3b8';
      ctx.font = '500 11px Inter, sans-serif';
      ctx.textAlign = 'left';
      ctx.fillText(slice.label + ' (' + slice.value + ')', lx + 10, legendY + 4);
      lx += 90;
    });
  }

  function drawTrendChart(trend) {
    var canvas = $('canvas-trend');
    if (!canvas) return;
    var ctx = canvas.getContext('2d');
    var dpr = window.devicePixelRatio || 1;
    var rect = canvas.parentElement.getBoundingClientRect();
    canvas.width = rect.width * dpr;
    canvas.height = rect.height * dpr;
    ctx.scale(dpr, dpr);
    canvas.style.width = rect.width + 'px';
    canvas.style.height = rect.height + 'px';
    var w = rect.width, h = rect.height;
    ctx.clearRect(0, 0, w, h);

    if (!trend.length) {
      ctx.fillStyle = '#475569';
      ctx.font = '500 14px Inter, sans-serif';
      ctx.textAlign = 'center';
      ctx.fillText('No trend data yet', w / 2, h / 2);
      return;
    }

    var padding = { top: 20, right: 20, bottom: 30, left: 40 };
    var chartW = w - padding.left - padding.right;
    var chartH = h - padding.top - padding.bottom;

    ctx.strokeStyle = 'rgba(148, 163, 184, 0.08)';
    ctx.lineWidth = 1;
    for (var i = 0; i <= 4; i++) {
      var y = padding.top + (chartH / 4) * i;
      ctx.beginPath();
      ctx.moveTo(padding.left, y);
      ctx.lineTo(w - padding.right, y);
      ctx.stroke();
      ctx.fillStyle = '#475569';
      ctx.font = '500 10px Inter, sans-serif';
      ctx.textAlign = 'right';
      ctx.fillText(Math.round(100 - i * 25), padding.left - 8, y + 4);
    }

    var scores = trend.map(function (t) { return t.score; });
    var maxPoints = scores.length;
    var stepX = chartW / Math.max(maxPoints - 1, 1);

    var gradient = ctx.createLinearGradient(0, padding.top, 0, h - padding.bottom);
    gradient.addColorStop(0, 'rgba(99, 102, 241, 0.2)');
    gradient.addColorStop(1, 'rgba(99, 102, 241, 0)');

    ctx.beginPath();
    ctx.moveTo(padding.left, padding.top + chartH - (scores[0] / 100) * chartH);
    for (var i = 1; i < maxPoints; i++) {
      var x = padding.left + stepX * i;
      var y2 = padding.top + chartH - (scores[i] / 100) * chartH;
      ctx.lineTo(x, y2);
    }
    var lastX = padding.left + stepX * (maxPoints - 1);
    ctx.lineTo(lastX, padding.top + chartH);
    ctx.lineTo(padding.left, padding.top + chartH);
    ctx.closePath();
    ctx.fillStyle = gradient;
    ctx.fill();

    ctx.beginPath();
    ctx.moveTo(padding.left, padding.top + chartH - (scores[0] / 100) * chartH);
    for (var i = 1; i < maxPoints; i++) {
      var x = padding.left + stepX * i;
      var y2 = padding.top + chartH - (scores[i] / 100) * chartH;
      ctx.lineTo(x, y2);
    }
    ctx.strokeStyle = '#6366f1';
    ctx.lineWidth = 2.5;
    ctx.lineJoin = 'round';
    ctx.stroke();

    for (var i = 0; i < maxPoints; i++) {
      var x = padding.left + stepX * i;
      var y2 = padding.top + chartH - (scores[i] / 100) * chartH;
      var dotColor = '#22c55e';
      if (scores[i] > 70) dotColor = '#ef4444';
      else if (scores[i] > 30) dotColor = '#f59e0b';
      ctx.beginPath();
      ctx.arc(x, y2, 4, 0, Math.PI * 2);
      ctx.fillStyle = dotColor;
      ctx.fill();
      ctx.strokeStyle = document.documentElement.getAttribute('data-theme') === 'dark' ? '#080c18' : '#ffffff';
      ctx.lineWidth = 2;
      ctx.stroke();
    }
  }

  function renderAlerts(alerts) {
    var container = $('alerts-list');
    if (!container) return;
    if (!alerts.length) {
      container.innerHTML = '<div class="empty-state"><svg width="36" height="36" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5"><path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/></svg><p>No alerts yet — start analyzing transactions</p></div>';
      return;
    }
    container.innerHTML = alerts.map(function (a) {
      var level = a.risk_level.toLowerCase();
      var reasons = Array.isArray(a.reasons) ? a.reasons : [];
      var reason = reasons[0] || 'Flagged for review';
      var scoreColor = level === 'high' ? 'var(--danger)' : 'var(--warning)';
      return '<div class="alert-item">' +
        '<div class="alert-dot ' + level + '"></div>' +
        '<div class="alert-info">' +
          '<div class="alert-txn">' + a.txn_id + ' — ' + formatCurrency(a.amount, a.currency || 'INR') + '</div>' +
          '<div class="alert-reason">' + reason + '</div>' +
        '</div>' +
        '<div class="alert-score" style="color:' + scoreColor + '">' + a.risk_score + '</div>' +
      '</div>';
    }).join('');
  }

  // ========================================
  // TRANSACTION ANALYSIS
  // ========================================
  function initAnalyzeView() {
    var form = $('txn-form');

    // Website trust live check
    var trustTimeout;
    $('txn-website').addEventListener('input', function () {
      clearTimeout(trustTimeout);
      var website = this.value.trim();
      if (!website) {
        $('website-trust-badge').style.display = 'none';
        $('website-trust-display').value = '';
        return;
      }
      trustTimeout = setTimeout(async function () {
        try {
          var trust = await api('/api/website-trust?website=' + encodeURIComponent(website));
          var badge = $('website-trust-badge');
          badge.style.display = 'inline-flex';
          badge.className = 'trust-badge ' + trust.trust_level;
          badge.textContent = trust.trust_level === 'trusted' ? '✔ Trusted' :
                              trust.trust_level === 'suspicious' ? '⚠ Suspicious' : '⚠ Unverified';
          $('website-trust-display').value = trust.name + ' (Score: ' + (trust.trust_score * 100).toFixed(0) + '%)';
        } catch (e) {
          $('website-trust-badge').style.display = 'none';
        }
      }, 400);
    });

    // Quick test buttons
    qsa('.quick-test').forEach(function (btn) {
      btn.addEventListener('click', function () {
        $('txn-amount').value = this.dataset.amount;
        $('txn-currency').value = this.dataset.currency || 'INR';
        $('txn-country').value = this.dataset.country || 'India';
        $('txn-website').value = this.dataset.website || '';
        $('txn-website').dispatchEvent(new Event('input'));
      });
    });

    // Form submit
    form.addEventListener('submit', async function (e) {
      e.preventDefault();
      await analyzeTransaction();
    });

    // Simulate fraud buttons
    $('btn-simulate-fraud').addEventListener('click', simulateFraud);
    $('btn-simulate-fraud-2').addEventListener('click', simulateFraud);
  }

  async function analyzeTransaction() {
    var btn = $('btn-analyze');
    btn.disabled = true;
    btn.innerHTML = '<span class="spinner"></span> Analyzing...';
    try {
      var payload = {
        amount: parseFloat($('txn-amount').value),
        currency: $('txn-currency').value,
        transaction_country: $('txn-country').value,
        transaction_state: $('txn-state').value,
        website: $('txn-website').value.trim(),
        product_rating: parseFloat($('txn-product-rating').value) || 0,
        product_reviews: parseInt($('txn-product-reviews').value) || 0,
      };
      if (!payload.amount || payload.amount <= 0) {
        showToast('Please enter a valid amount', 'error');
        return;
      }
      var result = await api('/api/predict', { method: 'POST', body: JSON.stringify(payload) });
      renderResult(result);
      showToast(
        result.risk_level === 'High' ? '🚨 HIGH RISK detected!' :
        result.risk_level === 'Medium' ? '⚠ Medium risk — review needed' :
        '✅ Transaction appears safe',
        result.risk_level === 'High' ? 'error' :
        result.risk_level === 'Medium' ? 'warning' : 'success'
      );
    } catch (err) {
      showToast('Analysis failed: ' + err.message, 'error');
    } finally {
      btn.disabled = false;
      btn.innerHTML = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="8"/><path d="m21 21-4.35-4.35"/></svg> Analyze Risk';
    }
  }

  async function simulateFraud() {
    try {
      showToast('Simulating fraudulent transaction...', 'warning');
      var result = await api('/api/simulate-fraud', { method: 'POST' });
      navigateTo('analyze');
      setTimeout(function () { renderResult(result); }, 200);
      showToast('🚨 Fraud simulation complete — ' + (result.scenario || 'High Risk'), 'error');
    } catch (err) {
      showToast('Simulation failed: ' + err.message, 'error');
    }
  }

  function renderResult(result) {
    $('result-placeholder').style.display = 'none';
    var card = $('result-card');
    card.style.display = 'block';

    var level = result.risk_level.toLowerCase();
    var scoreColor = level === 'high' ? '#ef4444' : level === 'medium' ? '#f59e0b' : '#22c55e';
    var circumference = 2 * Math.PI * 55;
    var offset = circumference - (result.risk_score / 100) * circumference;

    var trustHTML = '';
    if (result.website_trust) {
      var t = result.website_trust;
      var trustClass = t.trust_level === 'trusted' ? 'trusted' : t.trust_level === 'suspicious' ? 'suspicious' : 'unverified';
      var trustIcon = t.trust_level === 'trusted' ? '✔' : '⚠';
      var trustLabel = t.trust_level === 'trusted' ? 'Trusted Platform' : t.trust_level === 'suspicious' ? 'Suspicious Website' : 'Unverified Website';
      trustHTML = '<div class="trust-badges"><span class="trust-badge ' + trustClass + '">' + trustIcon + ' ' + trustLabel + '</span>';
      if (result.product_rating > 0) {
        trustHTML += '<span class="product-rating">⭐ ' + result.product_rating + (result.product_reviews > 0 ? ' (' + result.product_reviews + ' reviews)' : '') + '</span>';
      }
      trustHTML += '</div>';
    }

    card.innerHTML =
      '<div class="result-status-bar">' +
        '<span class="result-txn-id">' + result.transaction_id + '</span>' +
        '<span class="risk-badge ' + level + '">' + result.risk_level + ' Risk</span>' +
      '</div>' +
      '<div class="result-score-display">' +
        '<div class="result-score-ring">' +
          '<svg viewBox="0 0 130 130">' +
            '<circle class="score-ring-bg" cx="65" cy="65" r="55"/>' +
            '<circle class="score-ring-fill" cx="65" cy="65" r="55" stroke="' + scoreColor + '" stroke-dasharray="' + circumference + '" stroke-dashoffset="' + offset + '"/>' +
          '</svg>' +
          '<div class="result-score-value" style="color:' + scoreColor + '">' + result.risk_score + '</div>' +
        '</div>' +
        '<div class="result-score-label">Risk Score / 100</div>' +
      '</div>' +
      trustHTML +
      '<div class="result-details">' +
        '<div class="result-row"><span class="result-row-label">Amount</span><span class="result-row-value">' + formatCurrency(result.amount, result.currency) + '</span></div>' +
        '<div class="result-row"><span class="result-row-label">Currency</span><span class="result-row-value">' + result.currency + '</span></div>' +
        '<div class="result-row"><span class="result-row-label">Fraud Probability</span><span class="result-row-value">' + (result.fraud_probability * 100).toFixed(1) + '%</span></div>' +
        '<div class="result-row"><span class="result-row-label">Rule Adjustment</span><span class="result-row-value">' + (result.rule_adjustment >= 0 ? '+' : '') + result.rule_adjustment + ' pts</span></div>' +
        (result.behavior ? '<div class="result-row"><span class="result-row-label">Behavior Avg</span><span class="result-row-value">' + formatCurrency(result.behavior.average, result.currency) + '</span></div>' : '') +
        (result.behavior ? '<div class="result-row"><span class="result-row-label">History</span><span class="result-row-value">' + result.behavior.count + ' transactions</span></div>' : '') +
      '</div>' +
      '<div class="result-reasons"><h4>Risk Analysis</h4><ul>' + result.reasons.map(function (r) { return '<li>' + r + '</li>'; }).join('') + '</ul></div>';
  }

  // ========================================
  // HISTORY
  // ========================================
  async function loadHistory() {
    var tbody = $('txn-table-body');
    if (!tbody) return;
    tbody.innerHTML = '<tr><td colspan="7"><div class="loading-overlay"><span class="spinner"></span> Loading...</div></td></tr>';
    try {
      var data = await api('/api/transactions?limit=50');
      var txns = data.transactions || [];
      if (!txns.length) {
        tbody.innerHTML = '<tr><td colspan="7"><div class="empty-state"><p>No transactions yet — go analyze some!</p></div></td></tr>';
        return;
      }
      tbody.innerHTML = txns.map(function (t) {
        var level = (t.risk_level || 'Low').toLowerCase();
        var scoreClass = 'score-' + level;
        var date = t.created_at ? new Date(t.created_at + 'Z').toLocaleString('en-IN', { day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit' }) : '-';
        return '<tr>' +
          '<td><span style="font-weight:600;font-size:.82rem;color:var(--gray-400)">' + (t.txn_id || '-') + '</span></td>' +
          '<td><span class="txn-amount">' + formatCurrency(t.amount, t.currency) + '</span><span class="txn-currency">' + (t.currency || 'INR') + '</span></td>' +
          '<td>' + (t.transaction_country || '-') + (t.transaction_state ? ', ' + t.transaction_state : '') + '</td>' +
          '<td>' + (t.website || '-') + '</td>' +
          '<td><span class="txn-score ' + scoreClass + '">' + (t.risk_score || 0) + '</span></td>' +
          '<td><span class="txn-risk-pill ' + level + '">' + (t.risk_level || 'Low') + '</span></td>' +
          '<td><span class="txn-date">' + date + '</span></td>' +
        '</tr>';
      }).join('');
    } catch (err) {
      tbody.innerHTML = '<tr><td colspan="7"><div class="empty-state"><p>Failed to load history</p></div></td></tr>';
    }
  }

  // ========================================
  // NAVIGATION HANDLERS
  // ========================================
  function initNavigation() {
    // All nav links (across all navbars)
    qsa('.nav-links a[data-view]').forEach(function (link) {
      link.addEventListener('click', function (e) {
        e.preventDefault();
        navigateTo(link.dataset.view);
      });
    });

    // All logo clicks in app views → dashboard
    ['dash-logo', 'analyze-logo', 'history-logo'].forEach(function (id) {
      var el = $(id);
      if (el) el.addEventListener('click', function (e) { e.preventDefault(); navigateTo('dashboard'); });
    });

    // Quick action buttons
    if ($('btn-goto-analyze')) $('btn-goto-analyze').addEventListener('click', function () { navigateTo('analyze'); });
    if ($('btn-goto-history')) $('btn-goto-history').addEventListener('click', function () { navigateTo('history'); });
    if ($('btn-refresh-history')) $('btn-refresh-history').addEventListener('click', loadHistory);

    // Mobile toggles
    $('mobile-toggle').addEventListener('click', function () {
      $('nav-links').classList.toggle('active');
    });
  }

  // ========================================
  // INIT
  // ========================================
  document.addEventListener('DOMContentLoaded', function () {
    initTheme();
    initLanding();
    initNavigation();
    initAuthForms();
    initAnalyzeView();
    initAuth();
  });

})();

