import json, os, re, urllib.request, urllib.error

cfg = open('/root/.hermes/profiles/xendeep/config.yaml').read()
m = re.search(r'api_key:\s*(\S+)', cfg)
key = os.environ.get('TESTKEY') or (m.group(1).strip('"\'' ) if m else '')

def call(model):
    body = json.dumps({
        "model": model, "stream": False, "max_tokens": 16,
        "messages": [{"role": "user", "content": "say OK"}]
    }).encode()
    req = urllib.request.Request("http://localhost:20128/v1/chat/completions", data=body,
                                 headers={"Content-Type": "application/json",
                                          "Authorization": "Bearer " + key})
    try:
        with urllib.request.urlopen(req, timeout=45) as r:
            raw = r.read().decode()
            ids = re.findall(r'"model":"([^"]+)"', raw)
            if not ids:
                ids = re.findall(r'"model":\s*"([^"]+)"', raw)
            return f"OK via {ids[0] if ids else '?'}"
    except urllib.error.HTTPError as e:
        return f"HTTP {e.code}: {e.read().decode()[:120]}"
    except Exception as e:
        return f"ERR {type(e).__name__}: {str(e)[:100]}"

for model in ["combo-free", "My-Combo", "combo-safe", "lowcombo"]:
    print(f"{model:<14} -> {call(model)}")
