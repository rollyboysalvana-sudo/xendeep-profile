/* Provider Management tab — module kanban_mods/provmgmt.js
 *
 * Dipanggil server-side (tanpa f-string escaping), jadi file JS murni.
 * Mendaftarkan diri sebagai "view module" via window.KanbanViews,
 * supaya app utama tinggal nge-mount tanpa perlu tau detail tab ini.
 *
 * Update: edit file ini + reload halaman. Nggak ganggu tab kanban/novel/monitoring.
 */
(function () {
  'use strict';

  let PM = { providers: [], keys: [], free_models: [], models: [],
             prov_summary: {}, model_summary: {}, health: {}, signup: [], timestamp: 0 };
  let pmInterval = null;

  async function load() {
    try {
      const r = await fetch('/api/provider-mgmt');
      if (!r.ok) throw new Error('HTTP ' + r.status);
      PM = await r.json();
    } catch (e) {
      const vm = document.getElementById('view-provmgmt');
      if (vm) vm.innerHTML = '<div class="pm-container"><div class="kosong">gagal muat: '
        + String(e) + '</div></div>';
      return;
    }
    render();
  }

  function start() {
    stop();
    load();
    pmInterval = setInterval(load, 60000);
  }

  function stop() {
    if (pmInterval) { clearInterval(pmInterval); pmInterval = null; }
  }

  function esc(s) {
    const d = document.createElement('div');
    d.textContent = s == null ? '' : s;
    return d.innerHTML;
  }

  function render() {
    const vm = document.getElementById('view-provmgmt');
    if (!vm) return;
    const summary = PM.prov_summary || {};
    const msum = PM.model_summary || {};
    const health = PM.health || {};
    let h = '<div class="pm-container">';

    // ── summary stats ──
    h += '<div class="pm-summary">';
    h += '<div class="pm-stat"><div class="num">' + (summary.total || 0) + '</div><div class="lbl">Providers</div></div>';
    h += '<div class="pm-stat"><div class="num">' + (summary.active || 0) + '</div><div class="lbl">Active</div></div>';
    h += '<div class="pm-stat"><div class="num">' + (summary.free || 0) + '</div><div class="lbl">Free Tier</div></div>';
    h += '<div class="pm-stat"><div class="num">' + (msum.total || 0) + '</div><div class="lbl">Models</div></div>';
    h += '<div class="pm-stat"><div class="num">' + (msum.free || 0) + '</div><div class="lbl">Free Models</div></div>';
    h += '</div>';

    // ── provider cards ──
    h += '<div class="pm-section"><h3>Provider Status</h3><div class="pm-prov-grid">';
    (PM.providers || []).forEach(function (p) {
      const stClass = 'st-' + p.status;
      const stBadge = p.status === 'active' ? 'ok'
        : (p.status === 'inactive' || p.status === 'banned' ? 'err' : 'warn');
      let badges = '';
      if (p.free) badges += '<span class="pm-badge free">FREE</span>';
      const ks = p.key_status || '';
      if (p.needs_key) {
        if (ks === 'no-key') badges += '<span class="pm-badge no-key">NEEDS KEY</span>';
        else if (ks === 'encrypted' || ks.indexOf('configured') === 0) badges += '<span class="pm-badge ok-key">key set</span>';
        else if (ks === 'oauth') badges += '<span class="pm-badge ok-key">OAuth</span>';
      }
      const cbs = health.circuit_breakers || [];
      const cb = cbs.find(function (x) { return x.provider === p.provider; });
      if (cb && cb.state === 'open') badges += '<span class="pm-badge no-key">breaker OPEN</span>';
      if (p.backoff_level > 0) badges += '<span class="pm-badge no-key">backoff L' + p.backoff_level + '</span>';
      h += '<div class="pm-prov-card ' + stClass + '">'
        + '<div class="pm-prov-name">' + esc(p.provider) + '</div>'
        + '<div class="pm-prov-meta">'
        + '<span class="badge-' + stBadge + '">' + esc(p.status) + '</span>'
        + badges
        + '<span class="tag2">prio ' + (p.global_priority || p.priority || '-') + '</span>'
        + '</div>'
        + '<div style="margin-top:6px;font-size:10px;color:var(--text-muted)">last: '
        + esc(p.last_tested || 'n/a') + '</div>'
        + '</div>';
    });
    h += '</div></div>';

    // ── daftar akun: provider yang belum terhubung (link daftar) ──
    const notConnected = (PM.signup || []).filter(function (s) { return !s.connected; });
    if (notConnected.length) {
      h += '<div class="pm-section"><h3>Daftar Akun (belum terhubung)</h3>';
      h += '<table class="pm-model-table"><thead><tr>'
        + '<th>Provider</th><th>Tipe</th><th>Link Daftar / Ambil Key</th><th>Catatan</th></tr></thead><tbody>';
      notConnected.forEach(function (s) {
        const freeTag = s.has_free ? '<span class="pm-badge free">FREE</span>' : '';
        h += '<tr>'
          + '<td><strong>' + esc(s.provider) + '</strong> ' + freeTag + '</td>'
          + '<td>' + esc(s.auth_type || '-') + '</td>'
          + '<td><a class="pm-link" href="' + esc(s.signup) + '" target="_blank" rel="noopener">'
          + esc(s.signup) + '</a></td>'
          + '<td class="pm-note">' + esc(s.note || '') + '</td>'
          + '</tr>';
      });
      h += '</tbody></table></div>';
    }

    // ── API key boxes ──
    const keyEntries = (PM.keys || []).filter(function (k) { return k.needs_key; });
    h += '<div class="pm-section"><h3>API Keys</h3>';
    if (keyEntries.length) {
      keyEntries.forEach(function (k) {
        const isSet = k.key_status === 'encrypted' || (k.key_status || '').indexOf('configured') === 0;
        const fbClass = isSet ? 'ok' : '';
        h += '<div class="pm-key-box" data-provider="' + esc(k.provider) + '">'
          + '<div class="pm-key-label">' + esc(k.provider)
          + ' <span class="pm-badge ' + (isSet ? 'ok-key' : 'no-key') + '">' + esc(k.key_status) + '</span>'
          + '</div>'
          + '<form onsubmit="return window.KanbanModules.provmgmt.setKey(\'' + esc(k.provider) + '\', this)">'
          + '<input type="password" name="key" placeholder="Paste API key for ' + esc(k.provider) + '..." autocomplete="off">'
          + '<button type="submit">Set</button></form>'
          + '<div class="pm-key-fb ' + fbClass + '" id="pm-fb-' + esc(k.provider) + '">'
          + (isSet ? '\u2713 Key sudah diset' : '\u26A0 Key belum diset') + '</div>'
          + '</div>';
      });
    } else {
      h += '<div class="kosong">Semua provider sudah punya key atau pakai OAuth/free access.</div>';
    }
    h += '</div>';

    // ── tambah akun baru (multi-akun / key pool) ──
    h += '<div class="pm-section"><h3>Tambah Akun Baru</h3>';
    h += '<div class="pm-addform">'
      + '<label>Provider'
      + '<select id="pm-add-provider">';
    // opsi: semua provider yang terhubung + semua yang ada di registry
    const provNames = [];
    (PM.providers || []).forEach(function (p) { if (provNames.indexOf(p.provider) < 0) provNames.push(p.provider); });
    (PM.signup || []).forEach(function (s) { if (provNames.indexOf(s.provider) < 0) provNames.push(s.provider); });
    provNames.forEach(function (n) {
      h += '<option value="' + esc(n) + '">' + esc(n) + '</option>';
    });
    h += '</select></label>'
      + '<label>Nama akun<input id="pm-add-name" placeholder="cth: akun-2" /></label>'
      + '<label>API Key<input id="pm-add-key" type="password" placeholder="(opsional utk noauth/oauth)" /></label>'
      + '<button onclick="window.KanbanModules.provmgmt.addAccount()">Tambah</button>'
      + '<span class="pm-add-fb" id="pm-add-fb"></span>'
      + '</div>'
      + '<div class="pm-note">Multi-akun = key pool. Akun baru masuk OmniRoute provider_connections;'
      + ' router pakai untuk fallback antar akun yang sama.</div>'
      + '</div>';

    // ── free models table ──
    h += '<div class="pm-section"><h3>Free Models (' + (PM.free_models || []).length + ')</h3>';
    h += '<table class="pm-model-table"><thead><tr>'
      + '<th>Provider</th><th>Model</th><th>Context</th><th>Reasoning</th>'
      + '<th>Tools</th><th>Vision</th><th>Status</th></tr></thead><tbody>';
    (PM.free_models || []).slice(0, 30).forEach(function (m) {
      const c = m.caps || {};
      const stBadge = m.status === 'available'
        ? '<span class="badge-ok">available</span>' : '<span class="badge-err">unavailable</span>';
      h += '<tr>'
        + '<td>' + esc(m.provider) + '</td>'
        + '<td><strong>' + esc(m.model) + '</strong></td>'
        + '<td class="num">' + (c.context_window || '-') + '</td>'
        + '<td class="ctr">' + (c.reasoning ? '\u2713' : '') + '</td>'
        + '<td class="ctr">' + (c.tool_call ? '\u2713' : '') + '</td>'
        + '<td class="ctr">' + (c.vision ? '\u2713' : '') + '</td>'
        + '<td>' + stBadge + '</td>'
        + '</tr>';
    });
    h += '</tbody></table></div>';

    // ── health: circuit breakers ──
    const cbs = health.circuit_breakers || [];
    if (cbs.length) {
      h += '<div class="pm-section"><h3>Circuit Breakers (' + cbs.length + ')</h3>';
      h += '<table class="pm-model-table"><thead><tr>'
        + '<th>Provider</th><th>Model</th><th>State</th><th>Failures</th><th>Last Failure</th>'
        + '</tr></thead><tbody>';
      cbs.forEach(function (cb) {
        const stClass = cb.state === 'open' ? 'badge-err'
          : (cb.state === 'half-open' ? 'badge-warn' : 'badge-ok');
        h += '<tr><td>' + esc(cb.provider) + '</td><td>' + esc(cb.model || '-') + '</td>'
          + '<td><span class="' + stClass + '">' + esc(cb.state) + '</span></td>'
          + '<td class="num">' + (cb.consecutive_failures || 0) + '</td>'
          + '<td>' + esc(cb.last_failure_at || '-') + '</td></tr>';
      });
      h += '</tbody></table></div>';
    }

    // ── health: last errors ──
    const errs = health.last_errors || [];
    if (errs.length) {
      h += '<div class="pm-section"><h3>Last Provider Errors</h3>';
      errs.slice(0, 10).forEach(function (e) {
        h += '<div class="rec-item rec-warn"><strong>' + esc(e.provider) + '</strong> \u2014 '
          + esc(e.last_error || 'unknown')
          + ' <span style="color:var(--text-muted);font-size:10px">' + esc(e.last_error_at || '') + '</span></div>';
      });
      h += '</div>';
    }

    // ── health: quota ──
    const quotas = health.quota || [];
    if (quotas.length) {
      h += '<div class="pm-section"><h3>Quota Usage</h3>';
      h += '<table class="pm-model-table"><thead><tr>'
        + '<th>Provider</th><th>Model</th><th>Tokens Used</th><th>Limit</th><th>Window Reset</th>'
        + '</tr></thead><tbody>';
      quotas.forEach(function (q) {
        h += '<tr><td>' + esc(q.provider) + '</td><td>' + esc(q.model || '-') + '</td>'
          + '<td class="num">' + (q.tokens_used || 0).toLocaleString() + '</td>'
          + '<td class="num">' + (q.token_limit ? q.token_limit.toLocaleString() : '-') + '</td>'
          + '<td>' + esc(q.window_reset || '-') + '</td></tr>';
      });
      h += '</tbody></table></div>';
    }

    // ── footer ──
    h += '<div class="pm-footer">Data dari nirouter :20130 \u00B7 OmniRoute storage.sqlite \u00B7 auto-refresh 60s'
      + ' \u00B7 ' + new Date((PM.timestamp || 0) * 1000).toLocaleString('id') + '</div>';
    h += '</div>';

    vm.innerHTML = h;
  }

  async function setKey(provider, form) {
    const key = form.key.value.trim();
    const fb = document.getElementById('pm-fb-' + provider);
    if (!key) { if (fb) { fb.textContent = 'Key kosong'; fb.className = 'pm-key-fb err'; } return false; }
    if (fb) { fb.textContent = 'Menyimpan...'; fb.className = 'pm-key-fb'; }
    try {
      const r = await fetch('/api/provider-key', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ provider: provider, key: key })
      });
      const j = await r.json();
      if (j.ok) {
        if (fb) { fb.textContent = '\u2713 Key sudah diset untuk ' + provider; fb.className = 'pm-key-fb ok'; }
        form.key.value = '';
        setTimeout(load, 1000);
      } else {
        if (fb) { fb.textContent = '\u2717 ' + (j.error || 'gagal'); fb.className = 'pm-key-fb err'; }
      }
    } catch (e) {
      if (fb) { fb.textContent = '\u2717 ' + e.message; fb.className = 'pm-key-fb err'; }
    }
    return false;
  }

  async function addAccount() {
    const provider = (document.getElementById('pm-add-provider') || {}).value || '';
    const name = (document.getElementById('pm-add-name') || {}).value || '';
    const key = (document.getElementById('pm-add-key') || {}).value || '';
    const fb = document.getElementById('pm-add-fb');
    if (!provider) { if (fb) { fb.textContent = 'Pilih provider'; fb.className = 'pm-add-fb err'; } return; }
    if (fb) { fb.textContent = 'Menyimpan...'; fb.className = 'pm-add-fb'; }
    try {
      const r = await fetch('/api/provider-add-account', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ provider: provider, name: name, key: key })
      });
      const j = await r.json();
      if (j.ok) {
        if (fb) { fb.textContent = '\u2713 Akun "' + (j.account || name || 'main') + '" ditambahkan ke ' + provider; fb.className = 'pm-add-fb ok'; }
        const k = document.getElementById('pm-add-key'); if (k) k.value = '';
        const nn = document.getElementById('pm-add-name'); if (nn) nn.value = '';
        setTimeout(load, 1000);
      } else {
        if (fb) { fb.textContent = '\u2717 ' + (j.error || 'gagal'); fb.className = 'pm-add-fb err'; }
      }
    } catch (e) {
      if (fb) { fb.textContent = '\u2717 ' + e.message; fb.className = 'pm-add-fb err'; }
    }
  }

  // ── register as a view module ──
  window.KanbanModules = window.KanbanModules || {};
  window.KanbanModules.provmgmt = {
    viewId: 'view-provmgmt',
    start: start,
    stop: stop,
    load: load,
    setKey: setKey,
    addAccount: addAccount,
  };
})();
