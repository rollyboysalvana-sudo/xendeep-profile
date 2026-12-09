/* PTB — Provider Triage Board tab (kanban 8081)
 * Data: GET /api/ptb (OmniRoute DB, read-only)
 * Pola: decision-first (DTB). 5 lane keputusan + top bar angka-aksi.
 * Modul: window.KanbanModules.ptb (viewId, start, stop, load)
 */
(function () {
  'use strict';

  var PTB_LANES = ['fix', 'schedule', 'delegate', 'defer', 'drop'];
  var PTB_LANE_INFO = {
    fix:      { label: 'Fix Now',        desc: 'banned / error / expired / P1 aktif / CB open', icon: '🔧' },
    schedule: { label: 'Jadwalkan',      desc: 'expires <48 jam / err >50% / P2', icon: '📅' },
    delegate: { label: 'Limpaahkan',     desc: 'idle / P3 / butuh swap owner', icon: '🤝' },
    defer:    { label: 'Tunda',          desc: 'low / review nanti', icon: '⏸️' },
    drop:     { label: 'Buang / Klarifikasi', desc: 'tidak dipakai / mati', icon: '🗑️' }
  };
  var PTB_ORDER = ['fix', 'schedule', 'delegate', 'defer', 'drop'];

  var timer = null;
  var state = null;
  var ptbFilter = 'all';
  var ptbDraft = {}; // per provider_key: {impact,urgency,risk,effort, lane, reason, next_action}
  var _stopFlag = false;

  function el(id) { return document.getElementById(id); }
  function esc(s) {
    return String(s == null ? '' : s)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;').replace(/'/g, '&#39;');
  }
  function deltaLabel(s) {
    s = Math.max(0, s | 0);
    if (s < 60) return s + 's';
    var m = Math.floor(s / 60);
    if (m < 60) return m + 'm ' + (s % 60) + 's';
    var h = Math.floor(m / 60);
    if (h < 24) return h + 'j ' + (m % 60) + 'm';
    return Math.floor(h / 24) + 'h ' + (h % 24) + 'j';
  }
  function relTime(ts, now) {
    if (!ts) return '';
    var d = now - ts;
    if (d < 60) return d + 's lalu';
    if (d < 3600) return Math.floor(d / 60) + 'm lalu';
    if (d < 86400) return Math.floor(d / 3600) + 'j lalu';
    return Math.floor(d / 86400) + 'h lalu';
  }

  async function load() {
    if (_stopFlag) return;
    try {
      var r = await fetch('/api/ptb');
      var j = await r.json();
      if (_stopFlag) return;
      state = j;
      render();
    } catch (e) {
      var v = el('view-ptb');
      if (v) v.innerHTML = '<div class="ptb-err">gagal muat PTB: ' + esc(e.message) + '</div>';
    }
  }

  function findProvider(key) {
    if (!state || !state.providers) return null;
    for (var i = 0; i < state.providers.length; i++) {
      if (state.providers[i].key === key) return state.providers[i];
    }
    return null;
  }

  function render() {
    var v = el('view-ptb');
    if (!v || !state) return;
    if (state.db_error) {
      v.innerHTML = '<div class="ptb-err">DB error: ' + esc(state.db_error) + '</div>';
      return;
    }
    var out = '';
    out += renderTopbar(state.topbar || {});
    out += renderFilter();
    out += renderLanes(state);
    v.innerHTML = '<div class="ptb-container">' + out + '</div>';
    wire();
  }

  function renderTopbar(t) {
    var chips = '';
    function chip(cls, label, n, ids) {
      return '<span class="ptb-chip ' + cls + '" title="' + esc((ids || []).join(', ')) + '">'
        + label + ' <b>' + n + '</b></span>';
    }
    chips += chip('p1', 'P1 aktif', t.p1_active || 0, t.p1_active_ids);
    chips += chip('warn', 'Expires <48j', t.exp_48h || 0, t.exp_48h_ids);
    chips += chip('warn', 'Rate-limited', t.rate_limited || 0, t.rate_limited_ids);
    chips += chip('p1', 'Err >50%', t.err_50pct || 0, t.err_50pct_ids);
    chips += chip('p1', 'Banned/Expired', t.banned_or_expired || 0, t.banned_or_expired_ids);
    chips += chip('', 'No-action', t.no_action || 0, t.no_action_ids);
    return '<div class="ptb-topbar">'
      + '<div class="ptb-topbar-title">Provider Triage Board <span class="ptb-sub">OmniRoute DB (read-only)</span></div>'
      + '<div class="ptb-chips">' + chips + '</div>'
      + '</div>';
  }

  function renderFilter() {
    var f = ptbFilter;
    return '<div class="ptb-filter">'
      + '<button data-f="all" class="' + (f === 'all' ? 'on' : '') + '">Semua</button>'
      + '<button data-f="fix" class="' + (f === 'fix' ? 'on' : '') + '">Fix Now only</button>'
      + '<button data-f="blocked" class="' + (f === 'blocked' ? 'on' : '') + '">Blocked / CB open</button>'
      + '<button data-f="noaction" class="' + (f === 'noaction' ? 'on' : '') + '">No-action only</button>'
      + '<button data-f="idle" class="' + (f === 'idle' ? 'on' : '') + '">Idle 24h</button>'
      + '</div>';
  }

  function renderLanes(st) {
    var cards = st.providers || [];
    var f = ptbFilter;
    var list = cards;
    if (f === 'fix') list = cards.filter(function (c) { return c.decision_lane === 'fix'; });
    else if (f === 'blocked') list = cards.filter(function (c) { return c.err_active || (c.cb && c.cb.state && c.cb.state.toUpperCase() === 'OPEN'); });
    else if (f === 'noaction') list = cards.filter(function (c) { return !(c.next_action || ''); });
    else if (f === 'idle') list = cards.filter(function (c) { return c.idle_24h; });

    var byLane = {};
    PTB_ORDER.forEach(function (l) {
      byLane[l] = list.filter(function (c) { return c.decision_lane === l; })
        .sort(function (a, b) { return (b.priority_score || 0) - (a.priority_score || 0); });
    });

    var h = '<div class="ptb-lanes">';
    PTB_ORDER.forEach(function (l) {
      var info = PTB_LANE_INFO[l];
      var cls = l === 'fix' ? 'l-fix' : l === 'schedule' ? 'l-sched' : l === 'delegate' ? 'l-deleg' : l === 'drop' ? 'l-drop' : 'l-defer';
      h += '<div class="ptb-lane ' + cls + '">'
        + '<div class="ptb-lane-head">' + info.icon + ' ' + info.label
        + '<span class="ptb-lane-n">' + byLane[l].length + '</span></div>'
        + '<div class="ptb-lane-desc">' + info.desc + '</div>';
      if (!byLane[l].length) h += '<div class="ptb-empty">kosong</div>';
      byLane[l].forEach(function (c) { h += ptbCard(c); });
      h += '</div>';
    });
    h += '</div>';
    return h;
  }

  function ptbCard(c) {
    var now = (state.now || Math.floor(Date.now() / 1000));
    var tierCls = 'p' + (c.tier || 3);
    var noAction = !(c.next_action || '');
    var badges = '<span class="ptb-tier ' + tierCls + '">P' + (c.tier || 3) + '</span>'
      + '<span class="ptb-score" title="skor 0.35·D + 0.30·U + 0.20·R + 0.15·(6−E)">' + (c.priority_score || 0) + '</span>';
    if (c.err_active) badges += '<span class="ptb-badge err">ERR ' + (c.err_pct || 0) + '%</span>';
    if (c.exp_soon) badges += '<span class="ptb-badge exp">⏰ exp</span>';
    if (c.rl_active) badges += '<span class="ptb-badge rl">⏳ rate-limit</span>';
    if (c.cb && c.cb.state && c.cb.state.toUpperCase() === 'OPEN') badges += '<span class="ptb-badge blocked">🔒 CB OPEN</span>';
    if (noAction) badges += '<span class="ptb-badge idle">NO ACTION</span>';

    var active = c.active ? '<span class="on">aktif</span>' : '<span class="off">nonaktif</span>';
    var lastUsed = c.last_used_s ? (' • ' + relTime(now - c.last_used_s, now)) : '';

    var next = c.next_action
      ? '<span class="ptb-next">' + esc(c.next_action) + '</span>'
      : '<span class="ptb-next empty">— tanpa next action</span>';

    function sel(id, label, val) {
      var o = '';
      for (var i = 1; i <= 5; i++) o += '<option value="' + i + '"' + (val === i ? ' selected' : '') + '>' + i + '</option>';
      return '<div style="flex:1;min-width:40px"><label>' + label + '</label>'
        + '<select data-pd="' + id + '" data-key="' + esc(c.key) + '" style="width:100%;background:#1e2230;color:#e6edf7;border:1px solid #2a2f42;border-radius:4px;font-size:10px">'
        + '<option value="">·</option>' + o + '</select></div>';
    }

    var btns = '<button data-act="triage" data-key="' + esc(c.key) + '" style="flex:1;background:#7bd6ff;color:#0f0f14;border:none;border-radius:4px;font-size:10px;font-weight:700;padding:4px;cursor:pointer">Simpan</button>';

    return '<div class="ptb-card ' + tierCls + '" data-key="' + esc(c.key) + '">'
      + '<div class="ptb-card-top">'
      + '<div class="ptb-card-title"><b>' + esc(c.provider || c.key) + '</b><span class="ptb-card-id">' + esc(c.name || c.key) + '</span></div>'
      + '<div class="ptb-badges">' + badges + '</div></div>'
      + '<div class="ptb-meta">' + active + '<span>• err24: ' + (c.err24 || 0) + '/' + (c.n24 || 0) + '</span><span>• 1h: ' + (c.n1h || 0) + '</span>' + lastUsed + '</div>'
      + '<div class="ptb-scores">'
      + sel('impact', 'D', c.impact)
      + sel('urgency', 'U', c.urgency)
      + sel('risk', 'R', c.risk)
      + sel('effort', 'E', c.effort)
      + '</div>'
      + '<div class="ptb-na">'
      + '<input type="text" data-pd="next_action" data-key="' + esc(c.key) + '" placeholder="Next action (wajib)" value="' + esc(c.next_action || '') + '">'
      + '<select data-pd="lane" data-key="' + esc(c.key) + '" title="override lane manual">'
      + '<option value="">lane auto (' + esc(c.decision_lane) + ')</option>'
      + PTB_ORDER.map(function (l) { return '<option value="' + l + '">' + PTB_LANE_INFO[l].label + '</option>'; }).join('')
      + '</select>'
      + '<input type="text" data-pd="reason" data-key="' + esc(c.key) + '" placeholder="alasan override (wajib jika manual)">'
      + btns
      + '</div>'
      + '<div class="ptb-fb" id="ptb-fb-' + esc(c.key) + '"></div>'
      + '</div>';
  }

  function wire() {
    var v = el('view-ptb');
    if (!v) return;
    v.querySelectorAll('.ptb-filter button').forEach(function (b) {
      b.addEventListener('click', function () {
        ptbFilter = b.dataset.f;
        v.querySelectorAll('.ptb-filter button').forEach(function (x) { x.classList.remove('on'); });
        b.classList.add('on');
        render();
      });
    });
    v.querySelectorAll('.ptb-card').forEach(function (cardEl) {
      var key = cardEl.dataset.key;
      var d = ptbDraft[key] || (ptbDraft[key] = {});
      cardEl.querySelectorAll('[data-pd]').forEach(function (inp) {
        var k = inp.dataset.pd;
        var cur = findProvider(key);
        var val = d[k] != null ? d[k] : (cur ? (k === 'lane' ? '' : (cur[k] || '')) : '');
        inp.value = val;
        inp.addEventListener('change', function () { d[k] = inp.value; });
        inp.addEventListener('input', function () { d[k] = inp.value; });
      });
      var save = cardEl.querySelector('[data-act="triage"]');
      if (save) save.addEventListener('click', function () { saveTriage(key, d, cardEl); });
    });
  }

  async function saveTriage(key, d, cardEl) {
    var fb = cardEl.querySelector('.ptb-fb');
    var payload = {
      action: 'ptb_triage',
      key: key,
      impact: parseInt(d.impact, 10) || 0,
      urgency: parseInt(d.urgency, 10) || 0,
      risk: parseInt(d.risk, 10) || 0,
      effort: parseInt(d.effort, 10) || 0,
      next_action: (d.next_action || '').trim(),
      decision_lane: d.lane || '',
      override_reason: (d.reason || '').trim()
    };
    if (payload.decision_lane && !payload.override_reason) {
      if (fb) { fb.textContent = 'alasan wajib untuk override lane'; fb.className = 'ptb-fb err'; }
      return;
    }
    try {
      var r = await fetch('/api/ptb', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });
      var j = await r.json();
      if (j.ok) {
        if (fb) { fb.textContent = '✓ tersimpan (lane ' + (j.lane || payload.decision_lane || 'auto') + ')'; fb.className = 'ptb-fb ok'; }
        setTimeout(load, 600);
      } else {
        if (fb) { fb.textContent = '✗ ' + (j.error || 'gagal'); fb.className = 'ptb-fb err'; }
      }
    } catch (e) {
      if (fb) { fb.textContent = '✗ ' + e.message; fb.className = 'ptb-fb err'; }
    }
  }

  function start() {
    _stopFlag = false;
    load();
    timer = setInterval(function () { if (!_stopFlag) load(); }, 30000);
  }
  function stop() {
    _stopFlag = true;
    if (timer) { clearInterval(timer); timer = null; }
  }

  window.KanbanModules = window.KanbanModules || {};
  window.KanbanModules.ptb = { viewId: 'view-ptb', start: start, stop: stop, load: load };
})();
