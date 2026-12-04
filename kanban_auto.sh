#!/bin/bash
# kanban_auto.sh — pastikan port 8081 (kanban dalang) up saat hermes/session nyala.
# Dipanggil dari ~/.bashrc. Guard: kalau port sudah nyala, tidak ngapain (anti-duplikat).
# Environment: PRoot-Distro Linux, tidak ada cron/systemd, hermes jalan sebagai proses.

PORT=8081
DB="/root/.hermes/kanban.db"
LOG="/tmp/kanban_server.log"

if ! curl -sf "http://localhost:${PORT}/" >/dev/null 2>&1; then
  nohup python3 /root/kanban_board_dalang.py --serve >"${LOG}" 2>&1 &
  # tunggu sebentar biar siap
  for i in $(seq 1 10); do
    if curl -sf "http://localhost:${PORT}/" >/dev/null 2>&1; then
      echo "kanban port ${PORT} up (PID $!)"
      exit 0
    fi
    sleep 1
  done
  echo "kanban port ${PORT} gagal naik, lihat ${LOG}" >&2
  exit 1
fi
