import os
from playwright.sync_api import sync_playwright

def publish_to_karyakarsa(email, password, title, content_path, price="0"):
    with sync_playwright() as p:
        # Gunakan chromium non-headless untuk memantau jika ada CAPTCHA manual
        browser = p.chromium.launch(headless=False)
        context = browser.new_context()
        page = context.new_page()

        print("Membuka halaman login Karyakarsa...")
        page.goto("https://karyakarsa.com/auth/login")

        # Masukkan kredensial (Sesuaikan selector dengan elemen asli Karyakarsa)
        page.fill("input[name='email']", email)
        page.fill("input[name='password']", password)
        page.click("button[type='submit']")

        print("Menunggu login selesai (Selesaikan CAPTCHA manual jika muncul)...")
        page.wait_for_url("**/dashboard**", timeout=60000)

        print("Membuka halaman buat karya...")
        page.goto("https://karyakarsa.com/create")

        # Baca isi file naskah
        with open(content_path, "r", encoding="utf-8") as f:
            story_text = f.read()

        # Isi formulir unggah
        page.fill("input[name='title']", title)
        page.fill("textarea[name='content']", story_text)
        
        # Contoh tombol terbit (Sesuaikan selector)
        # page.click("button:has-text('Terbitkan')")

        print("Formulir terisi. Periksa kembali di browser sebelum diterbitkan.")
        input("Tekan Enter di terminal jika sudah selesai...")
        browser.close()

if __name__ == "__main__":
    print("Skrip templat Playwright Karyakarsa siap.")
    # publish_to_karyakarsa("email@example.com", "password", "Judul Bab", "/path/to/naskah.txt")
