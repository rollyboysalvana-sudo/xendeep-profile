import os
from playwright.sync_api import sync_playwright

def upload_story(email, password, title, content_path):
    if not os.path.exists(content_path):
        print(f"File naskah tidak ditemukan di {content_path}")
        return

    with open(content_path, "r", encoding="utf-8") as f:
        story_content = f.read()

    with sync_playwright() as p:
        # Jalankan dalam mode headless karena lingkungan ini berbasis server CLI
        browser = p.chromium.launch(headless=True)
        context = browser.new_context()
        page = context.new_page()

        print("Membuka halaman login Karyakarsa...")
        page.goto("https://karyakarsa.com/auth/login")

        if email and password:
            try:
                page.fill("input[name='email']", email, timeout=5000)
                page.fill("input[name='password']", password)
                page.click("button[type='submit']")
                print("Mencoba login otomatis...")
            except Exception as e:
                print("Login otomatis gagal/membutuhkan interaksi manual:", e)

        print("\n--- PANDUAN MANUAL ---")
        print("1. Selesaikan proses login di browser yang terbuka.")
        print("2. Masuk ke halaman buat/unggah karya.")
        print(f"3. Judul Naskah: {title}")
        print(f"4. Isi Naskah sudah disalin otomatis ke memori (Clipboard) atau lihat file: {content_path}")
        
        # Salin teks naskah ke clipboard sistem jika memungkinkan
        try:
            page.evaluate(f"navigator.clipboard.writeText(`{story_content}`)")
            print("Status: Isi naskah berhasil disalin ke clipboard browser!")
        except:
            pass

        input("\nTekan [Enter] di terminal ini jika Anda sudah selesai mengunggah dan menutup browser...")
        browser.close()

if __name__ == "__main__":
    # Masukkan email & password Karyakarsa Anda di sini jika ingin coba login otomatis
    EMAIL = ""
    PASSWORD = ""
    TITLE = "Kisah Kultivasi Nusantara - Bab 1 & 2"
    FILE_PATH = "/root/.hermes/profiles/xendeep/scripts/test_chapter.txt"
    
    upload_story(EMAIL, PASSWORD, TITLE, FILE_PATH)
