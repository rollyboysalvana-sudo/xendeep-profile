/* /mods/schedule.js — Panel Jadwal Novel (Kanban Dalang) */
let _schedTimer = null;
let _schedAktif = null; // novel id yang sedang di-expand

function startScheduleRefresh() {
  stopScheduleRefresh();
  muatSchedule();
  _schedTimer = setInterval(muatSchedule, 30000); // refresh 30 detik
}
function stopScheduleRefresh() {
  if (_schedTimer) { clearInterval(_schedTimer); _schedTimer = null; }
}

async function muatSchedule() {
  const v = document.getElementById('view-schedule');
  if (!v) return;
  try {
    const [sres, rres] = await Promise.all([
      fetch('/api/schedule').then(r => r.json()),
      fetch('/api/roles-mapping').then(r => r.json()),
    ]);
    renderSchedule(v, sres, rres);
  } catch (e) {
    v.innerHTML = '<div class="sched-empty">Gagal muat jadwal: ' + esc(String(e)) + '</div>';
  }
}

function renderSchedule(v, data, roles) {
  const list = data.schedules || [];
  if (!list.length) {
    v.innerHTML = '<div class="sched-empty">Belum ada jadwal. Klik tombol "Inisialisasi" untuk membuat jadwal per-novel.</div>' +
      '<div class="sched-actions"><button class="sched-btn primary" onclick="initSchedule()">Inisialisasi Jadwal</button></div>';
    return;
  }

  let html = '<div class="sched-header"><h2>📅 Jadwal Novel</h2>' +
    '<span class="sched-refresh">Refresh otomatis 30 detik</span></div>';

  // Ringkasan card per-novel
  html += '<div class="sched-summary">';
  for (const s of list) {
    const p = s.progress || {selesai:0,total:0};
    const pct = p.total ? Math.round(p.selesai/p.total*100) : 0;
    const stClass = s.status === 'selesai' ? 'done' : (s.status === 'arsip' ? 'arch' : '');
    html += '<div class="sched-card ' + (_schedAktif===s.novel?'active':'') + '" data-novel="' + esc(s.novel) + '">' +
      '<div class="novel-title">' + esc(s.judul || s.novel) + '</div>' +
      '<div class="novel-status">' + esc(s.status || 'in-progress') + '</div>' +
      '<div class="progress-bar"><div class="progress-fill ' + stClass + '" style="width:' + pct + '%"></div></div>' +
      '<div class="progress-label">' + p.selesai + '/' + p.total + ' tahap selesai</div>' +
    '</div>';
  }
  html += '</div>';

  // Detail novel yang di-expand
  if (_schedAktif) {
    const sel = list.find(s => s.novel === _schedAktif);
    if (sel) html += renderNovelDetail(sel, roles);
  } else {
    html += '<div class="sched-detail"><div style="padding:20px;text-align:center;color:#888;font-size:13px">Klik kartu novel di atas untuk melihat detail jadwal</div></div>';
  }

  // Role mapping
  html += renderRoleMapping(roles);

  v.innerHTML = html;

  // Bind klik card
  v.querySelectorAll('.sched-card').forEach(c => {
    c.addEventListener('click', () => {
      const nid = c.dataset.novel;
      _schedAktif = (_schedAktif === nid) ? null : nid;
      muatSchedule();
    });
  });
}

function renderNovelDetail(s, roles) {
  let html = '<div class="sched-detail">';
  html += '<div class="track-title">' + esc(s.judul || s.novel) + ' <span style="font-weight:400;color:#888">— ' + esc(s.status||'') + '</span></div>';

  for (const [trackName, items] of Object.entries(s.tracks || {})) {
    if (!items.length) continue;
    const label = {daily:'Harian',weekly:'Mingguan',one_shot:'One-shot'}[trackName] || trackName;
    html += '<div class="track-title" style="font-size:12px;background:#1a1a1a">' + label + '</div>';
    html += '<table class="sched-table"><thead><tr>' +
      '<th>Tahap</th><th>Waktu</th><th>Owner</th><th>Output</th><th>Progress</th>' +
      '</tr></thead><tbody>';
    for (const item of items) {
      const pct = item.progress || 0;
      const cls = pct >= 100 ? 'done' : (pct > 0 ? 'partial' : '');
      const waktu = item.jam ? (item.hari ? item.hari + ' ' : '') + item.jam : (item.tanggal ? item.tanggal : '-');
      const ownerLabel = item.mapping ? (roles[item.mapping]?.owner || item.owner) : item.owner;
      html += '<tr>' +
        '<td class="tahap-name">' + esc(item.tahap) + '</td>' +
        '<td class="time-label">' + esc(waktu) + (item.durasi_menit ? ' <span style="color:#666">('+item.durasi_menit+'m)</span>' : '') + '</td>' +
        '<td><span class="owner-tag">' + esc(ownerLabel) + '</span></td>' +
        '<td style="color:#aaa;font-size:11px;max-width:200px;word-break:break-word">' + esc(item.output||'') + '</td>' +
        '<td class="progress-cell">' +
          '<div class="sched-progress-bar"><div class="sched-progress-fill ' + cls + '" style="width:' + pct + '%"></div></div>' +
          '<span class="sched-pct">' + pct + '%</span>' +
        '</td>' +
      '</tr>';
    }
    html += '</tbody></table>';
  }

  if (s.last_run) {
    html += '<div style="padding:10px 14px;font-size:11px;color:#888;border-top:1px solid #2a2a2a">' +
      'Last run: ' + esc(s.last_run) + ' | Status: ' + esc(s.last_status||'') + '</div>';
  }
  html += '</div>';
  return html;
}

function renderRoleMapping(roles) {
  let html = '<div class="role-mapping"><div class="role-title">🗺️ Mapping Peran Kerja (agar fokus tidak terdistraksi)</div><div class="role-grid">';
  for (const [key, val] of Object.entries(roles || {})) {
    html += '<div class="role-cell">' +
      '<div class="role-name">' + esc(key.toUpperCase()) + ' → ' + esc(val.owner) + '</div>' +
      '<div class="role-desc">' + esc(val.deskripsi) + '</div>' +
    '</div>';
  }
  html += '</div></div>';
  return html;
}

async function initSchedule() {
  if (!confirm('Inisialisasi jadwal default untuk semua novel? (yang sudah ada tidak akan ditimpa)')) return;
  const r = await fetch('/api/schedule', {
    method: 'POST',
    headers: {'Content-Type':'application/json'},
    body: JSON.stringify({action:'init'})
  }).then(r => r.json());
  alert('Jadwal diinisialisasi: ' + (r.created||[]).join(', '));
  _schedAktif = null;
  muatSchedule();
}
