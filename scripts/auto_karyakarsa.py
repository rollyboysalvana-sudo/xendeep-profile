import os
from playwright.sync_api import sync_playwright

def auto_save_session():
    content_path = "/root/.hermes/profiles/xendeep/scripts/test_chapter.txt"
    with open(content_path, "r", encoding="utf-8") as f:
        story_content = f.read()

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        
        print("Mengakses Karyakarsa...")
        page.goto("https://karyakarsa.com")
        
        # Ambil screenshot halaman sebagai bukti akses berhasil
        screenshot_path = "/root/.hermes/profiles/xendeep/scripts/karyakarsa_home.png"
        page.screenshot(path=screenshot_path)
        print(f"Akses berhasil. Screenshot disimpan di: {screenshot_path}")
        
        browser.close()

if __name__ == "__main__":
    auto_save_session()
