/* Control Center tab — module kanban_mods/control.js
 *
 * Dashboard kanban "Control Center": satu layar buat baca semua status kerja tim
 * (siapa ngerjain apa, sampai mana, deadline) + kasih komando lanjut (bikin task,
 * ubah status cepat, triage DTB). Dipanggil server-side sebagai "view module" via
 * window.KanbanModules.control — app utama tinggal nge-mount, nggak perlu tau detail.
 *
 * Sumber data: GET /api/control (baca live dari kanban.db, inkl. section dtb).
 * Mutasi: POST /api/control (quick-action: create / set / triage).
 *
 * DTB (Decision Triage Board, upgrade data-first → decision-first):
 *  - Top Bar sticky: angka yang memicu aksi (P1 overdue, due ≤24 jam,
 *    blocked >2 jam, tunggu approval >SLA, tanpa owner / next_action).
 *  - 5 lane KEPUTUSAN: Do Now / Schedule / Delegate / Defer / Drop.
 *  - Card: judul+ID, D/U/R/E (input), skor + badge P1-P4, SLA countdown,
 *    owner, blocker+usia, dependency, next action, tombol aksi.
 *  - Guardrail server-side (di /api/control): NO-ACTION tak boleh Do Now;
 *    P1 blocker>2 jam -> badge ESCALATE. Filter: P1 / blocked / no-action.
 */
(function () {
  'use strict';

  var CC = { now: 0, counts: {}, total: 0, active: [], deadlines: [],
             events: [], runs: [], team: [], assignees: [], dtb: null, loaded: false };
  var ccInterval = null;
  var activeSort = 'due'; // 'due' | 'activity'
  var dtbFilter = 'all'; // 'all' | 'p1' | 'blocked' | 'noaction'
  var dtbDraft = {};     // tid -> {impact, urgency, risk, effort, next_action, lane, reason}

  // peta status hermes -> badge label
  var ST_LABEL = { todo: 'todo', triage: 'triage', ready: 'ready',
    running: 'in-progress', scheduled: 'in-progress', blocked: 'blocked',
    review: 'review', done: 'done', cancelled: 'cancelled' };

  var DTB_LANE_INFO = {
    do_now:   { label: 'Do Now',       icon: '⚡', desc: 'Kerjakan / assign sekarang' },
    schedule: { label: 'Schedule',     icon: '🗓', desc: 'Jadwalkan dengan tanggal' },
    delegate: { label: 'Delegate',     icon: '🤝', desc: 'Limpahkan ke owner lain' },
    defer:    { label: 'Defer',        icon: '⏸',  desc: 'Tunda dengan review date' },
    drop:     { label: 'Drop/Review',  icon: '✂',  desc: 'Buang atau minta klarifikasi' }
  };
  var DTB_ORDER = ['do_now', 'schedule', 'delegate', 'defer', 'drop'];

  async function load() {
    try {
      var r = await fetch('/api/control');
      if (!r.ok) throw new Error('HTTP ' + r.status);
      CC = await r.json();
      CC.loaded = true;
      render();
    } catch (e) {
      var vc = document.getElementById('view-control');
      if (vc) vc.innerHTML = '<div class="cc-container"><div class="cc-section">' +
        '<div class="cc-empty">gagal muat control center: ' + String(e) + '</div></div></div>';
    }
  }

  function start() { stop(); load(); ccInterval = setInterval(load, 30000); }
  function stop() { if (ccInterval) { clearInterval(ccInterval); ccInterval = null; } }

  function esc(s) { var d = document.createElement('div'); d.textContent = s == null ? '' : s; return d.innerHTML; }

  // format detik relatif -> "3 mnt lalu" / "2 jam lagi"
  function relTime(ts, now) {
    if (!ts) return '—';
    var d = Math.abs(now - ts) / 1000;
    if (d < 60) return Math.floor(d) + ' dtk';
    if (d < 3600) return Math.floor(d / 60) + ' mnt';
    if (d < 86400) return Math.floor(d / 3600) + ' jam';
    return Math.floor(d / 86400) + ' hari';
  }
  function absTime(ts) {
    if (!ts) return '—';
    return new Date(ts * 1000).toLocaleString('id', { day: '2-digit', month: 'short', hour: '2-digit', minute: '2-digit' });
  }
  function deltaLabel(delta_s) {
    var s = Math.abs(delta_s);
    if (s < 3600) return Math.max(1, Math.floor(s / 60)) + ' mnt';
    if (s < 86400) return Math.floor(s / 3600) + ' jam ' + Math.floor((s % 3600) / 60) + ' mnt';
    return Math.floor(s / 86400) + ' hari ' + Math.floor((s % 86400) / 3600) + ' jam';
  }

  function render() {
    var vc = document.getElementById('view-control');
    if (!vc) return;
    var now = CC.now || Math.floor(Date.now() / 1000);
    var c = CC.counts;
    var cTodo = (c['todo'] || 0) + (c['triage'] || 0);
    var cReady = c['ready'] || 0;
    var cIP = (c['running'] || 0) + (c['scheduled'] || 0);
    var cBlocked = c['blocked'] || 0;
    var cDone = c['done'] || 0;
    var overdue = CC.deadlines.filter(function (d) { return d.overdue; }).length;

    var h = '<div class="cc-container">';

    // ── DTB: Decision Triage Board (decision-first) ──
    if (CC.dtb) h += dtbTopBar() + dtbBoard();

    // ── 1) Panel Ringkas ──
    h += '<div class="cc-section"><h3>📋 Ringkasan <span class="cc-sub">' + CC.total + ' task total</span></h3>'
      + '<div class="cc-glance">'
      + glance('todo', cTodo, 'Todo')
      + glance('ready', cReady, 'Ready')
      + glance('ip', cIP, 'In-Progress')
      + glance('blocked', cBlocked, 'Blocked')
      + glance('done', cDone, 'Done')
      + '</div></div>';

    // ── 2) Daftar Tugas Aktif ──
    h += '<div class="cc-section"><h3>🏃 Tugas Aktif <span class="cc-sub">'
      + CC.active.length + ' belum beres</span></h3>'
      + activeTable() + '</div>';

    // ── 3) Jadwal Kerjaan ──
    h += '<div class="cc-section"><h3>⏰ Jadwal & Deadline <span class="cc-sub">'
      + CC.deadlines.length + ' punya deadline' + (overdue ? ' · <span style="color:var(--err)">' + overdue + ' LEWAT</span>' : '') + '</span></h3>'
      + deadlineList() + '</div>';

    // ── 4) Riwayat / Apa Baru Saja ──
    h += '<div class="cc-section"><h3>🕓 Apa Baru Saja <span class="cc-sub">event + run terakhir</span></h3>'
      + historyFeed() + '</div>';

    // ── 5) Komando ──
    h += '<div class="cc-section"><h3>🎛 Komando</h3>' + commandForm() + '</div>';

    // ── 6) Status Tim ──
    h += '<div class="cc-section"><h3>👥 Status Tim</h3>' + teamGrid() + '</div>';

    h += '<div class="cc-footer">Live dari kanban.db · auto-refresh 30 detik · '
      + new Date(now * 1000).toLocaleString('id') + '</div>';
    h += '</div>';

    vc.innerHTML = h;

    // wire interaktif
    var sortSel = vc.querySelector('#cc-sort');
    if (sortSel) sortSel.addEventListener('change', function () { activeSort = sortSel.value; renderActiveTableOnly(vc); });

    var goBtn = vc.querySelector('#cc-cmd-go');
    if (goBtn) goBtn.addEventListener('click', createTask);

    vc.querySelectorAll('.cc-quick button').forEach(function (b) {
      b.addEventListener('click', function () { setStatus(b.dataset.id, b.dataset.t); });
    });

    // DTB wiring
    vc.querySelectorAll('.dtb-filter button').forEach(function (b) {
      b.addEventListener('click', function () {
        dtbFilter = b.dataset.f;
        vc.querySelectorAll('.dtb-filter button').forEach(function (x) { x.classList.remove('on'); });
        b.classList.add('on');
        renderDtbBoardOnly(vc);
      });
    });
    vc.querySelectorAll('.dtb-card').forEach(function (cardEl) {
      var tid = cardEl.dataset.id;
      var d = dtbDraft[tid] || (dtbDraft[tid] = {});
      cardEl.querySelectorAll('[data-dt]').forEach(function (inp) {
        var k = inp.dataset.dt;
        var cur = CC.dtb ? findCard(tid) : null;
        var val = d[k] != null ? d[k] : (cur ? cur[k] : null);
        inp.value = val == null ? '' : val;
        inp.addEventListener('change', function () { d[k] = inp.value; });
      });
      cardEl.querySelectorAll('.dtb-act button').forEach(function (b) {
        b.addEventListener('click', function () { dtbAct(b.dataset.btn, tid, cardEl); });
      });
      var trig = cardEl.querySelector('#dtb-tri-' + tid.replace(/[^a-z0-9]/gi, '_'));
      if (trig) trig.addEventListener('click', function () { saveTriage(tid); });
    });
  }

  // ───────────────────── DTB ─────────────────────
  function findCard(tid) {
    if (!CC.dtb) return null;
    for (var i = 0; i < CC.dtb.cards.length; i++) if (CC.dtb.cards[i].id === tid) return CC.dtb.cards[i];
    return null;
  }

  function dtbTopBar() {
    var tb = CC.dtb.topbar;
    function chip(cls, n, label, tip) {
      return '<div class="dtb-chip ' + cls + (n > 0 ? ' hot' : '') + '" title="' + esc(tip) + '">'
        + '<span class="dtb-chip-n">' + n + '</span><span class="dtb-chip-l">' + label + '</span></div>';
    }
    var h = '<div class="dtb-topbar" id="dtb-topbar">'
      + '<div class="dtb-topbar-title">🧭 DTB <span class="cc-sub">Decision Triage Board — keputusan dulu, data menyusul</span></div>'
      + '<div class="dtb-chips">'
      + chip('c-p1o', tb.p1_overdue, 'P1 overdue', 'Skor ≥4 & due_at sudah lewat')
      + chip('c-due', tb.due_24h, 'due ≤24 jam', 'Task jatuh tempo dalam 24 jam (atau sudah lewat)')
      + chip('c-blk', tb.blocked_gt2h, 'blocked >2 jam', 'Usia blocker dari event status terakhir')
      + chip('c-wait', tb.wait_approval, 'approval >SLA', 'Menunggu approval >1 hari kerja')
      + chip('c-noo', tb.no_owner, 'tanpa owner', 'Task belum punya assignee')
      + chip('c-noa', tb.no_action, 'tanpa aksi', 'Tanpa next_action — badge NO ACTION, tak bisa Do Now')
      + '</div></div>';
    return h;
  }

  function dtbBoard() {
    var cards = CC.dtb.cards;
    var f = dtbFilter;
    var list = cards;
    if (f === 'p1') list = cards.filter(function (c) { return c.tier === 1; });
    else if (f === 'blocked') list = cards.filter(function (c) { return c.blocked; });
    else if (f === 'noaction') list = cards.filter(function (c) { return !c.next_action; });
    var byLane = {};
    DTB_ORDER.forEach(function (l) {
      byLane[l] = list.filter(function (c) { return c.decision_lane === l; })
        .sort(function (a, b) { return b.priority_score - a.priority_score || (a.sla_due || 9e15) - (b.sla_due || 9e15); });
    });

    var h = '<div class="cc-section dtb-board-sec">'
      + '<h3>🧭 DTB — Board Keputusan <span class="cc-sub">' + list.length + ' task · guardrail otomatis + override manual (isi alasan)</span></h3>'
      + '<div class="dtb-filter">'
      + '<button data-f="all" class="' + (f === 'all' ? 'on' : '') + '">Semua</button>'
      + '<button data-f="p1" class="' + (f === 'p1' ? 'on' : '') + '">P1 only</button>'
      + '<button data-f="blocked" class="' + (f === 'blocked' ? 'on' : '') + '">Blocked only</button>'
      + '<button data-f="noaction" class="' + (f === 'noaction' ? 'on' : '') + '">No-action only</button>'
      + '</div>'
      + '<div class="dtb-lanes">';
    DTB_ORDER.forEach(function (l) {
      var info = DTB_LANE_INFO[l];
      var cls = l === 'do_now' ? 'l-donow' : l === 'schedule' ? 'l-sched' : l === 'drop' ? 'l-drop' : '';
      h += '<div class="dtb-lane ' + cls + '"><div class="dtb-lane-head">' + info.icon + ' ' + info.label
        + '<span class="dtb-lane-n">' + byLane[l].length + '</span><div class="dtb-lane-desc">' + info.desc + '</div></div>';
      if (!byLane[l].length) h += '<div class="cc-empty dtb-lane-empty">kosong</div>';
      byLane[l].forEach(function (c) { h += dtbCard(c); });
      h += '</div>';
    });
    h += '</div></div>';
    return h;
  }

  function dtbCard(c) {
    var now = CC.now || Math.floor(Date.now() / 1000);
    var tierCls = 'p' + c.tier;
    var noAction = !c.next_action;
    var badges = '<span class="dtb-tier ' + tierCls + '">P' + c.tier + '</span>'
      + '<span class="dtb-score" title="skor prioritas = 0.35·Dampak + 0.30·Urgensi + 0.20·Risiko + 0.15·(6−Effort)">' + c.priority_score + '</span>';
    if (c.escalate) badges += '<span class="dtb-badge esc">🚨 ESCALATE</span>';
    if (c.notify) badges += '<span class="dtb-badge notify">📣 notify</span>';
    if (c.blocked) badges += '<span class="dtb-badge blocked" title="usia blocker">'
      + '🔒 ' + relTime(now - c.blocker_age_s, now) + ' blocked</span>';
    if (noAction) badges += '<span class="dtb-badge noaction">NO ACTION</span>';

    var dl = c.sla_due ? '<span class="dtb-dl' + (c.overdue ? ' lewat' : '') + '">'
      + (c.overdue ? 'LEWAT ' : 'sisa ') + deltaLabel(Math.abs(c.due_delta_s)) + '</span>' : '<span class="dtb-dl">tanpa SLA</span>';

    var dep = c.dependency_n ? '<span class="dtb-dep" title="bergantung task lain">⇢ ' + c.dependency_n + ' dep</span>' : '';
    var depOf = ''; // dihitung dari task_links child -> card yang menunggu
    if (noAction && c.decision_lane === 'do_now') badges += '<span class="dtb-badge warn">! tidak boleh Do Now</span>';

    var next = c.next_action
      ? '<span class="dtb-next">' + esc(c.next_action) + '</span>'
      : '<span class="dtb-next empty">— tanpa next action (wajib diisi)</span>';

    function sel(id, label, val) {
      var o = '';
      for (var i = 1; i <= 5; i++) o += '<option value="' + i + '"' + (val === i ? ' selected' : '') + '>' + i + '</option>';
      return '<div class="dtb-field"><label>' + label + '</label><select data-dt="' + id + '" data-tid="' + c.id + '">'
        + '<option value="">·</option>' + o + '</select></div>';
    }

    var btns = '<div class="dtb-act">'
      + '<button data-btn="assign" title="assign & mulai kerjakan">Assign</button>'
      + '<button data-btn="escalate" title="tandai blocked + eskalasi">' + (c.escalate ? '🚨 ' : '') + 'Escalate</button>'
      + '<button data-btn="schedule" title="jadwalkan">Schedule</button>'
      + '<button data-btn="delegate" title="limpahkan ke owner lain">Delegate</button>'
      + '<button data-btn="drop" title="tunda/buang / minta klarifikasi">Drop</button>'
      + '</div>';

    return '<div class="dtb-card ' + tierCls + (c.escalate ? ' esc' : '') + '" data-id="' + esc(c.id) + '">'
      + '<div class="dtb-card-top">'
      + '<div class="dtb-card-title"><b>' + esc(c.title || c.id) + '</b><span class="dtb-card-id">' + esc(c.id) + '</span></div>'
      + '<div class="dtb-badges">' + badges + '</div></div>'
      + '<div class="dtb-meta">'
      + '<span class="dtb-owner">' + (c.owner ? '👤 ' + esc(c.owner) : '<i class="dtb-noown">tanpa owner</i>') + '</span>'
      + dl + dep + (c.auto ? '' : '<span class="dtb-dep" title="' + esc(c.override_reason || '') + '">manual: ' + esc(c.decision_lane) + '</span>')
      + '</div>'
      + '<div class="dtb-scores">' + sel('impact', 'D') + sel('urgency', 'U') + sel('risk', 'R') + sel('effort', 'E') + '</div>'
      + '<div class="dtb-na">'
      + '<input type="text" data-dt="next_action" data-tid="' + c.id + '" placeholder="Next action (wajib)" value="' + esc(c.next_action || '') + '">'
      + '<select data-dt="lane" data-tid="' + c.id + '" title="override lane manual — wajib isi alasan">'
      + '<option value="">lane auto (' + c.decision_lane + ')</option>'
      + DTB_ORDER.map(function (l) { return '<option value="' + l + '"' + ((dtbDraft[c.id] || {}).lane === l ? ' selected' : '') + '>' + DTB_LANE_INFO[l].label + '</option>'; }).join('')
      + '</select>'
      + '<input type="text" data-dt="reason" data-tid="' + c.id + '" placeholder="alasan override (wajib jika manual)">'
      + '<button id="dtb-tri-' + c.id.replace(/[^a-z0-9]/gi, '_') + '" type="button">Simpan</button>'
      + '</div>'
      + next
      + btns
      + '<div class="dtb-fb" id="dtb-fb-' + esc(c.id) + '"></div>'
      + '</div>';
  }

  function renderDtbBoardOnly(vc) {
    var sec = vc.querySelector('.dtb-board-sec');
    if (!sec || !CC.dtb) return;
    var tmp = document.createElement('div');
    tmp.innerHTML = '<div>' + dtbBoard() + '</div>';
    sec.replaceWith(tmp.firstChild);
    vc.querySelectorAll('.dtb-filter button').forEach(function (b) {
      b.addEventListener('click', function () {
        dtbFilter = b.dataset.f;
        vc.querySelectorAll('.dtb-filter button').forEach(function (x) { x.classList.remove('on'); });
        b.classList.add('on');
        renderDtbBoardOnly(vc);
      });
    });
    vc.querySelectorAll('.dtb-card').forEach(function (cardEl) {
      var tid = cardEl.dataset.id;
      var d = dtbDraft[tid] || (dtbDraft[tid] = {});
      cardEl.querySelectorAll('[data-dt]').forEach(function (inp) {
        var k = inp.dataset.dt;
        var cur = findCard(tid);
        var val = d[k] != null ? d[k] : (cur ? (k === 'lane' ? '' : cur[k]) : '');
        if (inp.tagName === 'SELECT') inp.value = (k === 'lane' && val === '') ? '' : (val || '');
        else inp.value = val == null ? '' : val;
        inp.addEventListener('change', function () { d[k] = inp.value; });
      });
      cardEl.querySelectorAll('.dtb-act button').forEach(function (b) {
        b.addEventListener('click', function () { dtbAct(b.dataset.btn, tid, cardEl); });
      });
      var trig = cardEl.querySelector('#dtb-tri-' + tid.replace(/[^a-z0-9]/gi, '_'));
      if (trig) trig.addEventListener('click', function () { saveTriage(tid); });
    });
  }

  function wireDtb(vc) {
    vc.querySelectorAll('.dtb-filter button').forEach(function (b) {
      b.addEventListener('click', function () {
        dtbFilter = b.dataset.f;
        vc.querySelectorAll('.dtb-filter button').forEach(function (x) { x.classList.remove('on'); });
        b.classList.add('on');
        render();
        wireDtb(document.getElementById('view-control'));
      });
    });
    vc.querySelectorAll('.dtb-card').forEach(function (cardEl) {
      var tid = cardEl.dataset.id;
      var d = dtbDraft[tid] || (dtbDraft[tid] = {});
      cardEl.querySelectorAll('[data-dt]').forEach(function (inp) {
        var k = inp.dataset.dt;
        var cur = findCard(tid);
        var val = d[k] != null ? d[k] : (cur ? (k === 'lane' ? '' : cur[k]) : '');
        if (inp.tagName === 'SELECT') {
          inp.value = (k === 'lane' && val === '') ? '' : (val || '');
        } else {
          inp.value = val == null ? '' : val;
        }
        inp.addEventListener('change', function () { d[k] = inp.value; });
      });
      cardEl.querySelectorAll('.dtb-act button').forEach(function (b) {
        b.addEventListener('click', function () { dtbAct(b.dataset.btn, tid, cardEl); });
      });
      var trig = cardEl.querySelector('#dtb-tri-' + tid.replace(/[^a-z0-9]/gi, '_'));
      if (trig) trig.addEventListener('click', function () { saveTriage(tid); });
    });
  }

  function gatherTriage(tid, cardEl) {
    var d = dtbDraft[tid] || {};
    function read(key) {
      var el = cardEl ? cardEl.querySelector('[data-dt="' + key + '"]') : null;
      if (el) return el.value;
      if (d[key] != null) return d[key];
      var c = findCard(tid);
      return c ? c[key] : '';
    }
    return {
      impact: read('impact'), urgency: read('urgency'), risk: read('risk'), effort: read('effort'),
      next_action: read('next_action'),
      decision_lane: read('lane'),
      override_reason: read('reason')
    };
  }

  async function saveTriage(tid) {
    var vc = document.getElementById('view-control');
    var cardEl = vc ? vc.querySelector('.dtb-card[data-id="' + tid + '"]') : null;
    var fb = document.getElementById('dtb-fb-' + tid);
    var t = gatherTriage(tid, cardEl);
    var payload = { action: 'triage', id: tid };
    ['impact', 'urgency', 'risk', 'effort', 'next_action', 'decision_lane', 'override_reason'].forEach(function (k) {
      if (t[k] !== '' && t[k] != null) payload[k] = t[k];
    });
    if (payload.decision_lane && !payload.override_reason) {
      if (fb) { fb.textContent = '✗ override lane manual wajib diisi alasannya'; fb.className = 'dtb-fb err'; }
      return;
    }
    if (fb) { fb.textContent = 'menyimpan…'; fb.className = 'dtb-fb'; }
    try {
      var r = await fetch('/api/control', { method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload) });
      var j = await r.json();
      if (j.ok) {
        if (fb) { fb.textContent = j.note ? ('✓ ' + j.note) : '✓ triage disimpan'; fb.className = 'dtb-fb ok'; }
        dtbDraft[tid] = {};
        setTimeout(load, 700);
      } else if (fb) { fb.textContent = '✗ ' + (j.error || 'gagal'); fb.className = 'dtb-fb err'; }
    } catch (e) {
      if (fb) { fb.textContent = '✗ ' + e.message; fb.className = 'dtb-fb err'; }
    }
  }

  async function dtbAct(btn, tid, cardEl) {
    var t = gatherTriage(tid, cardEl);
    var payload = { action: 'triage', id: tid, action_btn: btn };
    ['impact', 'urgency', 'risk', 'effort', 'next_action', 'decision_lane', 'override_reason'].forEach(function (k) {
      if (t[k] !== '' && t[k] != null) payload[k] = t[k];
    });
    if (payload.decision_lane && !payload.override_reason) {
      var fb0 = document.getElementById('dtb-fb-' + tid);
      if (fb0) { fb0.textContent = '✗ override lane manual wajib diisi alasannya'; fb0.className = 'dtb-fb err'; }
      return;
    }
    if (btn === 'assign') {
      var o = prompt('Assign ke owner baru:', (findCard(tid) || {}).owner || '');
      if (o != null) payload.owner = o;
    }
    var fb = document.getElementById('dtb-fb-' + tid);
    if (fb) { fb.textContent = 'memproses…'; fb.className = 'dtb-fb'; }
    try {
      var r = await fetch('/api/control', { method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload) });
      var j = await r.json();
      if (j.ok) {
        if (fb) { fb.textContent = j.note ? ('✓ ' + j.note) : '✓ ' + btn; fb.className = 'dtb-fb ok'; }
        dtbDraft[tid] = {};
        setTimeout(load, 700);
      } else if (fb) { fb.textContent = '✗ ' + (j.error || 'gagal'); fb.className = 'dtb-fb err'; }
    } catch (e) {
      if (fb) { fb.textContent = '✗ ' + e.message; fb.className = 'dtb-fb err'; }
    }
  }

  function glance(cls, n, label) {
    return '<div class="cc-glance-item s-' + cls + '"><div class="cc-num">' + n
      + '</div><div class="cc-lbl">' + label + '</div></div>';
  }

  function stBadge(status) {
    return '<span class="cc-st ' + esc(status) + '">' + esc(ST_LABEL[status] || status) + '</span>';
  }
  function progCell(pct, done, total) {
    if (total && total > 0) {
      var p = pct == null ? Math.round((done || 0) / total * 100) : pct;
      p = Math.max(0, Math.min(100, p));
      return '<div class="cc-prog"><div class="cc-bar"><div class="cc-fill" style="width:' + p + '%"></div></div>'
        + '<span style="font-size:10px;color:var(--text-muted)">' + p + '% · ' + (done || 0) + '/' + total + '</span></div>';
    }
    return '<span style="font-size:10px;color:var(--text-muted)">—</span>';
  }

  function activeRows() {
    var rows = CC.active.slice();
    if (activeSort === 'activity') {
      rows.sort(function (a, b) { return (b.last_heartbeat_at || b.created_at || 0) - (a.last_heartbeat_at || a.created_at || 0); });
    } else {
      rows.sort(function (a, b) {
        var da = a.due_at || Infinity, db = b.due_at || Infinity;
        if (da === db) return (b.created_at || 0) - (a.created_at || 0);
        return da - db;
      });
    }
    var body = '';
    if (!rows.length) {
      body = '<tr><td colspan="7"><div class="cc-empty">Tidak ada tugas aktif. Semua beres 🎉</div></td></tr>';
    } else {
      rows.forEach(function (t) {
        var lb = t.last_heartbeat_at ? relTime(t.last_heartbeat_at, CC.now) + ' lalu' : (t.created_at ? relTime(t.created_at, CC.now) + ' sejak buat' : '—');
        var dls = '';
        if (t.due_at) dls = '<div class="cc-dl' + ((CC.now - t.due_at) > 0 ? ' lewat' : '') + '">' + absTime(t.due_at) + '</div>';
        var quick = quickButtons(t);
        body += '<tr><td>' + stBadge(t.status) + ' <b>' + esc(t.title || t.id) + '</b><div style="font-size:10px;color:var(--text-muted)">' + esc(t.id) + '</div></td>'
          + '<td><span class="tag blue">' + esc(t.assignee || '(tanpa)') + '</span></td>'
          + '<td>' + progCell(t.progress_pct, t.done_steps, t.total_steps) + '</td>'
          + '<td>' + dls + '</td>'
          + '<td style="font-size:11px;color:var(--text-muted)">' + esc(t.stage || '—') + '</td>'
          + '<td style="font-size:11px;color:var(--text-muted)">' + lb + '</td>'
          + '<td style="white-space:nowrap">' + quick + '</td></tr>';
      });
    }
    return body;
  }

  function activeTable() {
    var sortSel = '<select id="cc-sort" style="background:var(--surface-2);color:var(--text);border:1px solid var(--border);border-radius:6px;padding:3px 6px;font-size:10.5px;margin-bottom:8px;font-family:inherit">'
      + '<option value="due"' + (activeSort === 'due' ? ' selected' : '') + '>urut: deadline</option>'
      + '<option value="activity"' + (activeSort === 'activity' ? ' selected' : '') + '>urut: aktivitas terakhir</option></select>';
    return sortSel + '<div style="overflow-x:auto"><table class="cc-table"><thead><tr>'
      + '<th>Judul</th><th>Pemilik</th><th>Progress</th><th>Deadline</th><th>Stage</th><th>Aktivitas</th><th>Komando</th>'
      + '</tr></thead><tbody id="cc-active-body">' + activeRows() + '</tbody></table></div>';
  }
  // refresh hanya body tabel aktif (tanpa re-render seluruh panel, biar sort tetap)
  function renderActiveTableOnly(vc) {
    var body = vc.querySelector('#cc-active-body');
    if (body) body.innerHTML = activeRows();
  }

  function quickButtons(t) {
    return '<div class="cc-quick" data-id="' + esc(t.id) + '">'
      + '<button data-id="' + esc(t.id) + '" data-t="ready" title="tandai ready">✓ ready</button>'
      + '<button data-id="' + esc(t.id) + '" data-t="blocked" title="tandai blocked">⚠ blocked</button>'
      + '<button data-id="' + esc(t.id) + '" data-t="done" title="tandai selesai">🏁 done</button></div>';
  }

  function deadlineList() {
    if (!CC.deadlines.length) return '<div class="cc-empty">Belum ada deadline yang tercatat.</div>';
    var out = '<div class="cc-sched">';
    CC.deadlines.forEach(function (d) {
      var dtxt = d.overdue
        ? '<span class="cc-overdue-badge">LEWAT ' + deltaLabel(d.delta_s) + '</span>'
        : '<span style="font-size:10px;color:var(--ok)">sisa ' + deltaLabel(d.delta_s) + '</span>';
      out += '<div class="cc-sched-row' + (d.overdue ? ' lewat' : '') + '">'
        + '<div class="cc-sched-date">' + absTime(d.due_at) + '</div>'
        + '<div class="cc-sched-title">' + stBadge(d.status) + ' <b>' + esc(d.title) + '</b>'
        + (d.assignee ? ' · ' + esc(d.assignee) : '') + '</div>'
        + dtxt
        + (d.overdue ? '' : '<span class="tag2" style="font-size:10px">' + esc(d.stage || '') + '</span>')
        + '</div>';
    });
    out += '</div>';
    return out;
  }

  function historyFeed() {
    var out = '<div class="cc-feed">';
    // gabungkan event + run lalu urut mundur
    var items = [];
    (CC.events || []).forEach(function (e) {
      items.push({ at: e.created_at || 0, kind: e.kind || 'event',
        body: e.title ? esc(e.title) : esc(e.task_id), payload: e.payload });
    });
    (CC.runs || []).forEach(function (r) {
      items.push({ at: r.ended_at || r.started_at || 0, kind: 'run:' + (r.outcome || r.status),
        body: '<b>' + esc(r.title || r.task_id) + '</b> · ' + esc(r.profile || '-') + (r.step_key ? ' · ' + esc(r.step_key) : ''),
        payload: r.summary });
    });
    items.sort(function (a, b) { return b.at - a.at; });
    items = items.slice(0, 60);
    if (!items.length) out += '<div class="cc-empty">Belum ada aktivitas tercatat.</div>';
    items.forEach(function (it) {
      var kindCls = 'cc-feed-kind';
      var low = it.kind.toLowerCase();
      if (/(crash|fail|gave_up|err|stale|reject)/.test(low)) kindCls += ' err';
      else if (/(done|success|promoted|unblocked|claimed|created|spawned)/.test(low)) kindCls += ' ok';
      var label = it.kind;
      if (label.indexOf('run:') === 0) label = '🔁 ' + label.slice(4);
      out += '<div class="cc-feed-item"><span class="' + kindCls + '">' + esc(label) + '</span>'
        + '<span class="cc-feed-body">' + it.body + (it.payload ? ' <span style="color:var(--text-muted);font-size:10px">· ' + esc(String(it.payload).slice(0, 120)) + '</span>' : '') + '</span>'
        + '<span class="cc-feed-time">' + relTime(it.at, CC.now) + ' lalu</span></div>';
    });
    out += '</div>';
    return out;
  }

  function commandForm() {
    var asgOpts = '<option value="">(tanpa pemilik)</option>';
    (CC.assignees || []).forEach(function (a) {
      asgOpts += '<option value="' + esc(a) + '">' + esc(a) + '</option>';
    });
    var nowMs = CC.now * 1000;
    var dlDefault = new Date(nowMs + 24 * 3600 * 1000).toISOString().slice(0, 16);
    return '<form class="cc-cmd-form" id="cc-cmd-form" onsubmit="return false">'
      + '<div class="cc-f-title"><label>Judul tugas</label><input id="cc-c-title" placeholder="cth: Revisi part 5 Sewa Jiwa"></div>'
      + '<div><label>Pemilik</label><select id="cc-c-asg">' + asgOpts + '</select></div>'
      + '<div><label>Prioritas</label><select id="cc-c-prio"><option value="0">normal</option><option value="1">tinggi</option><option value="2">segera</option></select></div>'
      + '<div><label>Deadline</label><input id="cc-c-due" type="datetime-local" value="' + dlDefault + '"></div>'
      + '<div class="cc-f-go"><button id="cc-cmd-go" type="button">+ Tambah Task</button></div>'
      + '</form><div class="cc-cmd-fb" id="cc-cmd-fb"></div>'
      + '<div style="font-size:10.5px;color:var(--text-muted);margin-top:4px">Task baru masuk status <b>todo</b>. '
      + 'Tombol cepat ready/blocked/done ada di setiap baris "Tugas Aktif" di atas.</div>';
  }

  function teamGrid() {
    if (!CC.team.length) return '<div class="cc-empty">Belum ada task ber-pemilik.</div>';
    var out = '<div class="cc-team-grid">';
    CC.team.forEach(function (t) {
      var la = t.last_aktif ? relTime(t.last_aktif, CC.now) + ' lalu' : '—';
      out += '<div class="cc-team-card' + (t.blocked > 0 ? ' has-blocked' : '') + '">'
        + '<div class="cc-team-name">🤖 ' + esc(t.assignee) + '</div>'
        + '<div class="cc-team-stats">'
        + '<span>open <b>' + t.open + '</b></span>'
        + (t.blocked > 0 ? '<span class="b">blocked <b>' + t.blocked + '</b></span>' : '<span>blocked <b>0</b></span>')
        + '<span>done <b>' + t.done + '</b></span>'
        + '<span>total <b>' + t.n + '</b></span></div>'
        + '<div class="cc-team-last">terakhir aktif: ' + la + '</div></div>';
    });
    out += '</div>';
    return out;
  }

  async function createTask() {
    var title = (document.getElementById('cc-c-title') || {}).value;
    var asg = (document.getElementById('cc-c-asg') || {}).value;
    var prio = (document.getElementById('cc-c-prio') || {}).value;
    var due = (document.getElementById('cc-c-due') || {}).value;
    var fb = document.getElementById('cc-cmd-fb');
    if (!title || !title.trim()) { if (fb) { fb.textContent = 'Judul wajib diisi'; fb.className = 'cc-cmd-fb err'; } return; }
    var dueTs = due ? Math.floor(new Date(due).getTime() / 1000) : 0;
    var btn = document.getElementById('cc-cmd-go');
    if (btn) { btn.disabled = true; btn.textContent = 'menambah...'; }
    try {
      var r = await fetch('/api/control', { method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ action: 'create', title: title.trim(), assignee: asg,
          priority: parseInt(prio, 10) || 0, due_at: dueTs }) });
      var j = await r.json();
      if (j.ok) {
        if (fb) { fb.textContent = '✓ Task "' + j.id + '" ditambahkan (status ' + j.status + ')'; fb.className = 'cc-cmd-fb ok'; }
        var ti = document.getElementById('cc-c-title'); if (ti) ti.value = '';
        setTimeout(load, 800);
      } else {
        if (fb) { fb.textContent = '✗ ' + (j.error || 'gagal'); fb.className = 'cc-cmd-fb err'; }
      }
    } catch (e) {
      if (fb) { fb.textContent = '✗ ' + e.message; fb.className = 'cc-cmd-fb err'; }
    } finally {
      if (btn) { btn.disabled = false; btn.textContent = '+ Tambah Task'; }
    }
  }

  async function setStatus(id, target) {
    try {
      var r = await fetch('/api/control', { method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ action: 'set', id: id, status: target }) });
      var j = await r.json();
      if (j.ok) { setTimeout(load, 800); }
      else { alert('gagal: ' + (j.error || 'task tak ditemukan')); }
    } catch (e) { alert('gagal: ' + e.message); }
  }

  // ── register as a view module ──
  window.KanbanModules = window.KanbanModules || {};
  window.KanbanModules.control = { viewId: 'view-control', start: start, stop: stop, load: load };
})();
