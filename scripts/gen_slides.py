import os

text_slides = [
    "HERMES AGENT: OPTIMASI DI ALAM LIAR",
    "1. Sandboxing & Keamanan\nNVIDIA OpenShell mengunci syscall & network.",
    "2. Memori Cerdas\nYantrikDB: Self-tuning, contradiction tracking.",
    "3. Multi-Provider Gateway\n9router rotasi & fallback otomatis.",
    "4. Token Watchdog (0 Token)\nSkrip background cegah kegagalan kuota.",
    "KESIMPULAN:\nOptimasi terbaik = Otonomi aman + Manajemen token ketat."
]

os.makedirs("/root/.hermes/profiles/xendeep/slides", exist_ok=True)
for i, slide in enumerate(text_slides):
    path = f"/root/.hermes/profiles/xendeep/slides/slide_{i+1}.txt"
    with open(path, "w") as f:
        f.write(slide)
print("Slides text generated successfully.")
