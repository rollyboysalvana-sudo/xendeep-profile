#!/usr/bin/env python3
"""
Model Catalog Watchdog — Memeriksa daftar model baru di localhost:20128/v1/models,
membandingkan dengan daftar yang diketahui, dan mencatat/melaporkan jika ada model baru.
"""
import json, urllib.request, os

HERMES_HOME = os.path.expanduser("~/.hermes/profiles/xendeep")
STATE_FILE = os.path.join(HERMES_HOME, "state", "known_models.json")
LOG_DIR = os.path.join(HERMES_HOME, "cron", "output", "model-watcher")

def main():
    os.makedirs(os.path.dirname(STATE_FILE), exist_ok=True)
    os.makedirs(LOG_DIR, exist_ok=True)
    
    try:
        req = urllib.request.Request("http://localhost:20128/v1/models")
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode())
            models = [m["id"] for m in data.get("data", [])]
    except Exception as e:
        # Gagal koneksi gateway -> diam (watchdog pattern)
        return

    # Load state sebelumnya
    known = []
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, "r") as f:
                known = json.load(f)
        except Exception:
            known = []

    if not known:
        # Inisialisasi awal
        with open(STATE_FILE, "w") as f:
            json.dump(models, f)
        return

    new_models = [m for m in models if m not in known]
    removed_models = [m for m in known if m not in models]

    if new_models or removed_models:
        # Simpan state baru
        with open(STATE_FILE, "w") as f:
            json.dump(models, f)

        # Cetak laporan (ditangkap cron untuk delivery)
        print("🔔 [Model Catalog Update]")
        if new_models:
            print(f"Model Baru Ditambahkan ({len(new_models)}):")
            for m in new_models:
                print(f"  + {m}")
        if removed_models:
            print(f"\nModel Dihapus/Hilang ({len(removed_models)}):")
            for m in removed_models:
                print(f"  - {m}")
    else:
        # Silent jika tidak ada perubahan
        pass

if __name__ == "__main__":
    main()
