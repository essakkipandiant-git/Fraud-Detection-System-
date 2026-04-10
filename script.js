// ========================================
// Neural Nexus — Landing Page Scripts
// ========================================

// Smooth scroll for navigation links
document.querySelectorAll('nav a[href^="#"]').forEach(function (link) {
  link.addEventListener('click', function (e) {
    var target = document.querySelector(this.getAttribute('href'));
    if (target) {
      e.preventDefault();
      target.scrollIntoView({ behavior: 'smooth' });
      // Close mobile menu if open
      var navLinks = document.getElementById('nav-links');
      if (navLinks) navLinks.classList.remove('active');
    }
  });
});

// Mobile menu toggle
var mobileToggle = document.getElementById('mobile-toggle');
var navLinks = document.getElementById('nav-links');

if (mobileToggle && navLinks) {
  mobileToggle.addEventListener('click', function () {
    navLinks.classList.toggle('active');
  });
}

// Navbar shadow on scroll
var navbar = document.getElementById('navbar');
window.addEventListener('scroll', function () {
  if (window.scrollY > 10) {
    navbar.classList.add('scrolled');
  } else {
    navbar.classList.remove('scrolled');
  }
});

// Intersection Observer for fade-in animations
var fadeElements = document.querySelectorAll('.fade-in');

var observer = new IntersectionObserver(function (entries) {
  entries.forEach(function (entry) {
    if (entry.isIntersecting) {
      entry.target.classList.add('visible');
      observer.unobserve(entry.target);
    }
  });
}, {
  threshold: 0.1,
  rootMargin: '0px 0px -40px 0px'
});

fadeElements.forEach(function (el) {
  observer.observe(el);
});


// ========================================
// BEHAVIOR TRACKING DEMO
// ========================================

(function () {
  var MAX_HISTORY = 5;
  var transactionHistory = [];
  var transactionCount = 0;

  var amountInput = document.getElementById('behavior-amount');
  var submitBtn = document.getElementById('behavior-submit');
  var historyPanel = document.getElementById('behavior-history');
  var resultPanel = document.getElementById('behavior-result');
  var resetBtn = document.getElementById('behavior-reset');

  if (!submitBtn) return; // Guard if section doesn't exist

  // Submit button click
  submitBtn.addEventListener('click', function () {
    var amount = parseFloat(amountInput.value);
    if (!amount || amount <= 0) return;
    
    var country = document.getElementById('behavior-country').value;
    var state = document.getElementById('behavior-state').value;
    var currency = document.getElementById('behavior-currency').value;
    
    processTransaction(amount, country, state, currency);
    amountInput.value = '';
    amountInput.focus();
  });

  // Enter key support
  amountInput.addEventListener('keydown', function (e) {
    if (e.key === 'Enter') {
      submitBtn.click();
    }
  });

  // Quick action buttons
  document.querySelectorAll('.quick-btn[data-amount]').forEach(function (btn) {
    btn.addEventListener('click', function () {
      var amount = parseFloat(this.getAttribute('data-amount'));
      if (amount) processTransaction(amount);
    });
  });

  // Reset button
  resetBtn.addEventListener('click', function () {
    transactionHistory = [];
    transactionCount = 0;
    renderHistory();
    resultPanel.innerHTML =
      '<div class="behavior-result-placeholder">' +
        '<svg width="40" height="40" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" style="color:var(--gray-300)"><path d="M12 2a10 10 0 1 0 10 10H12V2z"/><path d="M20.59 10A10 10 0 0 0 14 3.41"/><path d="M14 3.41V10h6.59"/></svg>' +
        '<p>Submit a transaction to see the result</p>' +
      '</div>';
  });

  function processTransaction(amount, txnCountry = "India", txnState = "Maharashtra", txnCurrency = "INR") {
    transactionCount++;
    var txnId = 'TX' + String(transactionCount).padStart(3, '0');

    // Check anomaly BEFORE adding to history
    var anomalyResult = checkAnomaly(amount);

    // Compute risk
    var result = computeRisk(amount, anomalyResult, txnId, txnCountry, txnState, txnCurrency);

    // Add to history (keep last MAX_HISTORY)
    transactionHistory.push({
      amount: amount,
      riskLevel: result.riskLevel,
      riskScore: result.riskScore
    });
    if (transactionHistory.length > MAX_HISTORY) {
      transactionHistory = transactionHistory.slice(-MAX_HISTORY);
    }

    // Render
    renderHistory();
    renderResult(result);
  }

  function checkAnomaly(newAmount) {
    if (transactionHistory.length < 2) {
      return { isAnomaly: false, avg: 0, ratio: 0, threshold: 0, historyCount: transactionHistory.length };
    }

    var recentAmounts = transactionHistory.map(function (t) { return t.amount; });
    var sum = recentAmounts.reduce(function (a, b) { return a + b; }, 0);
    var avg = sum / recentAmounts.length;
    var threshold = avg * 3;
    var ratio = avg > 0 ? (newAmount / avg) : 0;
    var isAnomaly = newAmount > threshold;

    return {
      isAnomaly: isAnomaly,
      avg: Math.round(avg),
      ratio: Math.round(ratio * 100) / 100,
      threshold: Math.round(threshold),
      historyCount: recentAmounts.length
    };
  }

  function computeRisk(amount, anomalyResult, txnId, txnCountry, txnState, txnCurrency) {
    var baseScore = 0;
    var reasons = [];

    // Rule 1: Large amount
    if (amount > 2000) {
      baseScore += 15;
      reasons.push('Large transaction amount (Rs.' + amount.toLocaleString() + ')');
    }

    // Rule 2: Behavior anomaly
    if (anomalyResult.isAnomaly) {
      baseScore += 25;
      reasons.push(
        'Behavior anomaly -- amount is ' + anomalyResult.ratio + 'x recent average ' +
        '(avg: Rs.' + anomalyResult.avg.toLocaleString() + ', threshold: Rs.' + anomalyResult.threshold.toLocaleString() + ')'
      );
    }

    // Rule 3: Extreme spending spike detected
    if (anomalyResult.isAnomaly && anomalyResult.ratio > 10) {
      baseScore += 20;
      reasons.push('Extremely unusual spending velocity (' + anomalyResult.ratio + 'x normal)');
    }

    // Rule 4: India Context Tracking - Currency
    if (txnCurrency !== "INR") {
      baseScore += 15;
      reasons.push('Foreign currency (' + txnCurrency + ') used by India-based user');
    }

    // Rule 5: India Context Tracking - Cross Border / Inter-State
    if (txnCountry.toLowerCase() !== "india") {
      baseScore += 20;
      reasons.push('Cross-border transaction anomaly (Origin: India, Txn: ' + txnCountry + ')');
      if (['russia', 'nigeria'].includes(txnCountry.toLowerCase())) {
        baseScore += 15;
        reasons.push('Transaction from unusually high-risk location');
      }
    } else if (txnState.toLowerCase() !== "maharashtra") {
      baseScore += 5;
      reasons.push('Inter-state transaction detected (Maharashtra -> ' + txnState + ')');
    }

    // Cap at 100
    var riskScore = Math.min(baseScore, 100);

    var riskLevel;
    if (riskScore <= 30) {
      riskLevel = 'Low';
    } else if (riskScore <= 70) {
      riskLevel = 'Medium';
    } else {
      riskLevel = 'High';
    }

    if (reasons.length === 0) {
      reasons.push('Transaction appears normal');
    }

    var status;
    if (riskLevel === 'High') {
      status = 'Alert Generated';
    } else if (riskLevel === 'Medium') {
      status = 'Review Needed';
    } else {
      status = 'Approved';
    }

    return {
      txnId: txnId,
      amount: amount,
      riskScore: riskScore,
      riskLevel: riskLevel,
      status: status,
      reasons: reasons,
      anomaly: anomalyResult
    };
  }

  function renderHistory() {
    var html = '<h4>Transaction History</h4>';

    if (transactionHistory.length === 0) {
      html += '<p class="history-empty">No transactions yet. Start entering amounts above.</p>';
      historyPanel.innerHTML = html;
      return;
    }

    html += '<ul class="history-list">';
    transactionHistory.forEach(function (txn, i) {
      var statusClass = 'history-status-safe';
      var statusText = 'Safe';
      if (txn.riskLevel === 'High') {
        statusClass = 'history-status-alert';
        statusText = 'Alert';
      } else if (txn.riskLevel === 'Medium') {
        statusClass = 'history-status-review';
        statusText = 'Review';
      }

      html += '<li class="history-item">' +
        '<span class="history-item-num">' + (i + 1) + '</span>' +
        '<span class="history-item-amount">Rs.' + txn.amount.toLocaleString() + '</span>' +
        '<span class="history-item-status ' + statusClass + '">' + statusText + '</span>' +
      '</li>';
    });
    html += '</ul>';

    // Stats
    var amounts = transactionHistory.map(function (t) { return t.amount; });
    var avg = Math.round(amounts.reduce(function (a, b) { return a + b; }, 0) / amounts.length);
    html += '<div class="history-stats">' +
      '<span><strong>Count:</strong> ' + transactionHistory.length + '/' + MAX_HISTORY + '</span>' +
      '<span><strong>Avg:</strong> Rs.' + avg.toLocaleString() + '</span>' +
      '<span><strong>3x Threshold:</strong> Rs.' + (avg * 3).toLocaleString() + '</span>' +
    '</div>';

    historyPanel.innerHTML = html;
  }

  function renderResult(result) {
    var badgeClass = 'result-badge-low';
    var scoreColor = 'var(--green)';
    if (result.riskLevel === 'High') {
      badgeClass = 'result-badge-high';
      scoreColor = 'var(--red)';
    } else if (result.riskLevel === 'Medium') {
      badgeClass = 'result-badge-medium';
      scoreColor = '#d97706';
    }

    var html = '<div class="behavior-result-card">' +
      '<div class="result-header">' +
        '<span class="result-txn-id">' + result.txnId + '</span>' +
        '<span class="result-badge ' + badgeClass + '">' + result.riskLevel + ' Risk</span>' +
      '</div>' +
      '<div class="result-score-display">' +
        '<div class="result-score-number" style="color:' + scoreColor + '">' + result.riskScore + '</div>' +
        '<div class="result-score-label">Risk Score / 100</div>' +
      '</div>' +
      '<div class="result-details">' +
        '<div class="result-row"><span class="result-row-label">Amount</span><span class="result-row-value">Rs.' + result.amount.toLocaleString() + '</span></div>' +
        '<div class="result-row"><span class="result-row-label">Status</span><span class="result-row-value">' + result.status + '</span></div>';

    if (result.anomaly.historyCount >= 2) {
      html += '<div class="result-row"><span class="result-row-label">Behavior Avg</span><span class="result-row-value">Rs.' + result.anomaly.avg.toLocaleString() + '</span></div>';
      html += '<div class="result-row"><span class="result-row-label">Spike Ratio</span><span class="result-row-value">' + result.anomaly.ratio + 'x</span></div>';
    }

    html += '</div>';

    // Reasons
    html += '<div class="result-reasons"><h5>Analysis</h5><ul>';
    result.reasons.forEach(function (r) {
      html += '<li>' + r + '</li>';
    });
    html += '</ul></div></div>';

    resultPanel.innerHTML = html;
  }
})();
