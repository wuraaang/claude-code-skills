# Patterns REST API — Batch & Avancé

Quand le MCP Comfy Pilot ne suffit pas (batch massif, upload d'images, download d'outputs), utiliser l'API REST directe via SSH.

## Accès REST via SSH

```bash
# Pattern générique
sshpass -p 'PASS' ssh -o StrictHostKeyChecking=no -p PORT root@IP \
  "curl -s http://localhost:8188/ENDPOINT"
```

Les credentials VPS sont dans MEMORY.md (jamais hardcodés).

## Endpoints REST

| Endpoint | Method | Usage |
|----------|--------|-------|
| `/prompt` | POST | Soumettre un workflow en format API |
| `/queue` | GET | État de la queue |
| `/history/{prompt_id}` | GET | Résultat/statut d'un job |
| `/object_info` | GET | Tous les types de nodes |
| `/object_info/{NodeType}` | GET | Inputs/options d'un node type |
| `/view?filename=X&type=output` | GET | Télécharger fichier output |
| `/upload/image` | POST | Uploader image (multipart) |
| `/system_stats` | GET | Info système (GPU, VRAM) |
| `/interrupt` | POST | Interrompre le job en cours |

## Format API vs Format Frontend

### Format API (pour POST `/prompt`)
Dict plat, clés = string node IDs :
```json
{
  "prompt": {
    "1": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": "model.safetensors"}},
    "2": {"class_type": "CLIPTextEncode", "inputs": {"text": "hello", "clip": ["1", 1]}},
    "3": {"class_type": "KSampler", "inputs": {"model": ["1", 0], "positive": ["2", 0], ...}}
  }
}
```

Références inter-nodes : `["node_id", output_index]`

### Format Frontend (ce que retourne `get_workflow`)
```json
{
  "nodes": [
    {"id": 1, "type": "CheckpointLoaderSimple", "pos": [100, 200], "widgets_values": ["model.safetensors"], ...}
  ],
  "links": [
    [1, 1, 1, 2, 0, "CLIP"]
  ]
}
```

**Le MCP `run` utilise le format frontend** (via le plugin browser). Pour du batch headless, il faut convertir en format API et soumettre via POST `/prompt`.

## Pattern : Batch submit-all-then-poll

Pour générer N images/vidéos, soumettre tous les jobs d'un coup puis poller dans une seule boucle.

```python
import json, urllib.request, time

COMFY_URL = "http://localhost:8188"

def submit(workflow_dict):
    payload = json.dumps({"prompt": workflow_dict}).encode("utf-8")
    req = urllib.request.Request(
        f"{COMFY_URL}/prompt",
        data=payload,
        headers={"Content-Type": "application/json"}
    )
    resp = urllib.request.urlopen(req)
    return json.loads(resp.read())["prompt_id"]

def get_history(prompt_id):
    resp = urllib.request.urlopen(f"{COMFY_URL}/history/{prompt_id}")
    return json.loads(resp.read())

# Phase 1 : Submit all
jobs = []
for i, params in enumerate(batch_params):
    wf = build_workflow(params)  # ta fonction
    pid = submit(wf)
    jobs.append((pid, params))
    print(f"Submitted {i+1}/{len(batch_params)}")

# Phase 2 : Poll
completed = set()
while len(completed) < len(jobs):
    for pid, params in jobs:
        if pid in completed:
            continue
        history = get_history(pid)
        if pid in history:
            status = history[pid].get("status", {})
            if status.get("completed") or status.get("status_str") in ("success", "error"):
                completed.add(pid)
                if len(completed) % 20 == 0:
                    print(f"Progress: {len(completed)}/{len(jobs)}")
    time.sleep(3)
```

### Conseils batch
- `"control_after_generate": "fixed"` dans KSampler (pas "randomize") pour seeds déterministes
- Incrémenter seed par job : `"seed": 42 + i`
- Les modèles ne se rechargent PAS entre les jobs (cache GPU)
- ComfyUI gère la queue — safe de soumettre des centaines de jobs
- **Écrire un .py** plutôt que des heredocs bash (guillemets dans f-strings = problèmes)

## Pattern : Découverte de modèles via REST

```bash
# Lister les checkpoints
curl -s http://localhost:8188/object_info/CheckpointLoaderSimple | python3 -c "
import json,sys; data=json.load(sys.stdin)
for m in data['CheckpointLoaderSimple']['input']['required']['ckpt_name'][0]: print(m)"

# Lister les LoRAs
curl -s http://localhost:8188/object_info/LoraLoader | python3 -c "
import json,sys; data=json.load(sys.stdin)
for l in data['LoraLoader']['input']['required']['lora_name'][0]: print(l)"

# Lister les UNETs
curl -s http://localhost:8188/object_info/UNETLoader | python3 -c "
import json,sys; data=json.load(sys.stdin)
for m in data['UNETLoader']['input']['required']['unet_name'][0]: print(m)"

# Lister les text encoders
curl -s http://localhost:8188/object_info/CLIPLoader | python3 -c "
import json,sys; data=json.load(sys.stdin)
for m in data['CLIPLoader']['input']['required']['clip_name'][0]: print(m)"
```

## Pattern : Validation d'inputs avant soumission

TOUJOURS vérifier les vrais noms d'inputs avant de construire un workflow :

```bash
# Voir tous les inputs d'un type de node
curl -s http://localhost:8188/object_info/KSampler | python3 -c "
import json,sys; data=json.load(sys.stdin)
info = data['KSampler']['input']
for cat in ('required', 'optional'):
    if cat in info:
        for name, spec in info[cat].items():
            print(f'{cat}: {name} = {spec}')"
```

## Pattern : Download output

```python
import urllib.request

# Récupérer le filename depuis l'historique
history = get_history(prompt_id)
outputs = history[prompt_id].get("outputs", {})
for node_id, node_out in outputs.items():
    images = node_out.get("images", [])
    if images:
        filename = images[0]["filename"]
        subfolder = images[0].get("subfolder", "")

# Télécharger
url = f"{COMFY_URL}/view?filename={urllib.request.quote(filename)}&type=output"
if subfolder:
    url += f"&subfolder={urllib.request.quote(subfolder)}"
resp = urllib.request.urlopen(url)
with open(f"/tmp/{filename}", "wb") as f:
    f.write(resp.read())
```

## Pattern : Upload image

```python
import urllib.request
from email.mime.multipart import MIMEMultipart

# Méthode simple via curl
# curl -X POST -F "image=@photo.png" http://localhost:8188/upload/image
```

Via SSH :
```bash
sshpass -p 'PASS' ssh -p PORT root@IP \
  "curl -X POST -F 'image=@/path/to/image.png' http://localhost:8188/upload/image"
```

## Pattern : Gestion d'erreurs HTTP 400

Quand POST `/prompt` retourne HTTP 400, le body contient les erreurs détaillées :

```python
try:
    resp = urllib.request.urlopen(req)
except urllib.error.HTTPError as e:
    error_body = json.loads(e.read())
    if "node_errors" in error_body:
        for node_id, errors in error_body["node_errors"].items():
            print(f"Node {node_id}: {errors}")
    # Causes fréquentes :
    # - Modèle pas trouvé
    # - Nom d'input invalide
    # - Type de connexion incompatible
    # - Node type inconnu
```

## Repos HuggingFace utiles

| Repo | Contenu |
|------|---------|
| `Kijai/LTX2.3_comfy` | LTX 2.3 diffusion, VAE, text encoders, LoRAs (fp8) |
| `Lightricks/LTX-2.3` | LTX 2.3 officiel, upscalers |
| `Comfy-Org/ltx-2` | Text encoders split files |
| `Comfy-Org/workflow_templates` | Templates de workflows officiels |
| `Lightricks/LTX-2.3-22b-IC-LoRA-Motion-Track-Control` | IC-LoRA Motion Track |
| `Lightricks/LTX-2.3-22b-IC-LoRA-Union-Control` | IC-LoRA Union Control |

Pour télécharger depuis HF, toujours convertir `/blob/main/` → `/resolve/main/` dans l'URL.
Pour les gros fichiers, préférer `aria2c -c -x16 -s16` avec header `Authorization: Bearer TOKEN`.
