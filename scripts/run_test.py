import os
from playwright.sync_api import sync_playwright

def test_publish():
    content_path = "/root/.hermes/profiles/xendeep/scripts/test_chapter.txt"
    with open(content_path, "r", encoding="utf-8") as f:
        text = f.read()

    print(f"Membaca naskah tes (Total karakter: {len(text)}):")
    print(text[:100] + "...\n")

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto("https://karyakarsa.com")
        print("Judul halaman Karyakarsa:", page.title())
        browser.close()

if __name__ == "__main__":
    test_publish()
