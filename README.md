# Xendeep Hermes Profile Blueprint
Repositori cetak biru (blueprint) untuk menduplikasi profil dan arsitektur Xendeep ke agen Hermes lain.

## Apa yang Termasuk di Sini?
- `SOUL.md`: Identitas Grandmaster & Mastermind (Xendeep), prinsip kerja, dan kepribadian tegas.
- `skills/`: Pustaka prosedur lengkap (termasuk `penjaga-token`, `publish-novel-indonesia`, dll).
- `scripts/`: Skrip otomasi latar belakang (`check_gateway.py`, `upload_to_karyakarsa.py`, dll).
- `multi_prov/`: Arsitektur multi-provider dan pool akun lokal.
- `multi_agent/`: Sistem orkestrasi multi-agen (Researcher, Coder, Reviewer).
- `cron/`: Konfigurasi cron jobs dan watchdog pemantau sistem.

---

## Panduan Instalasi & Manual Clone

Jika Anda ingin mereplikasi profil Xendeep ini ke mesin atau lingkungan Hermes baru secara manual melalui Git/GitHub, ikuti langkah-langkah berikut:

### 1. Clone Repositori Profil
Masuk ke terminal target, lalu clone repositori blueprint ini langsung ke direktori profil Hermes:
```bash
git clone https://github.com/USERNAME/xendeep-hermes-profile.git /root/.hermes/profiles/xendeep
```
*(Ganti URL di atas dengan link repositori GitHub Anda yang sebenarnya).*

### 2. Atur Variabel Lingkungan Profil
Pastikan sesi Hermes mengenali profil aktif ini:
```bash
export HERMES_PROFILE=xendeep
```
*(Tambahkan ke `~/.bashrc` atau `~/.zshrc` jika ingin permanen).*

### 3. Periksa Konfigurasi & Kunci API
Sesuaikan file `config.yaml` dan `.env` di dalam direktori profil jika ada perubahan *endpoint* atau *API key* lokal (misalnya gateway `localhost:20128`).
```bash
/opt/hermes-agent/bin/hermes config show
```

### 4. Jalankan Tes Validasi & Watchdog Token
Pastikan skrip penjaga token dan layanan latar belakang berjalan normal:
```bash
python3 ~/.hermes/profiles/xendeep/scripts/check_gateway.py --verbose
```

### 5. Aktifkan Cron Jobs Latar Belakang
Jika cron jobs persisten ingin dijalankan:
```bash
/opt/hermes-agent/bin/hermes cron list
```
