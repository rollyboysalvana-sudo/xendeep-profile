multi_agent/
├── __init__.py
├── orchestrator.py      # Otak utama pemecah tugas & pengarah agen
├── agents/
│   ├── __init__.py
│   ├── base_agent.py    # Template dasar agen (menerima prompt & pakai engine multi_prov)
│   ├── researcher.py    # Agen pencari data & fakta
│   ├── coder.py         # Agen pembuat kode / skrip
│   └── reviewer.py      # Agen penguji & pembersih kode
└── runner.py            # CLI / Titik eksekusi utama multi-agent
