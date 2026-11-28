import urllib.request
import json

req = urllib.request.Request("http://localhost:20128/v1/models", headers={"Authorization": "Bearer dummy"})
try:
    with urllib.request.urlopen(req, timeout=5) as r:
        data = json.loads(r.read().decode())
        print(f"Total available endpoints/models in 9router: {len(data.get('data', []))}")
        combos = [m['id'] for m in data.get('data', []) if 'combo' in m['id'].lower() or 'My-Combo' in m['id']]
        print("Detected Combos:", combos[:10])
        free_models = [m['id'] for m in data.get('data', []) if 'free' in m['id'].lower()]
        print("Sample Free models:", free_models[:10])
except Exception as e:
    print(f"Error: {e}")
