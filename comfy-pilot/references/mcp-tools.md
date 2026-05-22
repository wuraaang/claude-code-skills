# Comfy Pilot MCP — Référence complète des outils

## Table des matières
1. [get_workflow](#get_workflow)
2. [summarize_workflow](#summarize_workflow)
3. [get_node_types](#get_node_types)
4. [get_node_info](#get_node_info)
5. [get_status](#get_status)
6. [edit_graph](#edit_graph)
7. [run](#run)
8. [view_image](#view_image)
9. [center_on_node](#center_on_node)
10. [search_custom_nodes](#search_custom_nodes)
11. [install_custom_node](#install_custom_node)
12. [update_custom_node](#update_custom_node)
13. [uninstall_custom_node](#uninstall_custom_node)
14. [restart_comfyui](#restart_comfyui)
15. [download_model](#download_model)

> **Note** : le MCP expose **27 outils** au total (fork `feat/vps-resilience`). Ce document couvre les plus utilisés. Pour la liste exhaustive, voir `mcp_server.py` dans `~/Desktop/comfyui/project/comfy-pilot-fork/` — chaque `@mcp.tool(name="comfyui_*")` est un outil enregistré.

---

## get_workflow

Retourne le workflow complet du browser (nodes, connexions, widget values).

**Params** : aucun

**Endpoint interne** : `GET /claude-code/workflow` (live depuis le plugin browser). Fallback : `GET /history` (dernière entrée).

**Retour** :
- Live : `{source, workflow, workflow_api, timestamp}`
- History fallback : `{source, prompt_id, workflow, outputs}`

**Gotcha** : Si le plugin browser n'est pas chargé, tombe sur le fallback history qui ne contient que le dernier prompt exécuté, pas le graph live.

---

## summarize_workflow

Résumé compact du workflow en format TOON : canvas bounds, liste de nodes (id, type, title, pos, size), connexions, détection de collisions.

**Params** : aucun

**Endpoint interne** : Appelle `get_workflow()` en interne puis formate.

**Retour** : String TOON multi-lignes.

**Utile pour** : avoir une vue d'ensemble rapide sans parser tout le workflow. Détecte aussi les collisions entre nodes (overlap de rectangles).

---

## get_node_types

Recherche les types de nodes disponibles dans ComfyUI.

**Params** :
| Param | Type | Description |
|-------|------|-------------|
| `search` | string ou string[] | Terme(s) de recherche |
| `category` | string | Filtrer par catégorie (ex: "loaders", "sampling") |
| `fields` | string[] | Champs supplémentaires : `"inputs"`, `"outputs"`, `"description"`, `"input_types"`, `"output_types"` |

**Endpoint interne** : `GET /object_info` (cache 5 min)

**Retour** :
- Sans filtre : résumé par catégories
- Avec filtre : liste des nodes matchants en format TOON

**Exemple** :
```
get_node_types(search="LoraLoader", fields=["inputs"])
→ Liste tous les LoraLoaders avec leurs inputs (dont la liste des fichiers .safetensors disponibles)
```

**Gotcha** : Cache TTL de 300s. Après install d'un custom node, il peut ne pas apparaître immédiatement.

---

## get_node_info

Info détaillée sur un node spécifique **du workflow actuel**.

**Params** :
| Param | Type | Description |
|-------|------|-------------|
| `node_id` | string (requis) | ID du node dans le workflow |

**Endpoint interne** : `get_workflow()` + `GET /object_info`

**Retour** : type, position, taille, catégorie, inputs/outputs du type, connexions actuelles, widget values.

**ATTENTION** : C'est l'ID du node dans le workflow (ex: "3", "42"), PAS le type de node. Les widget values sont tronquées à 50 chars.

**Quand l'utiliser** : TOUJOURS avant un `edit_graph` pour vérifier les vrais noms d'inputs et les valeurs actuelles.

---

## get_status

Status ComfyUI : queue, stats système, historique.

**Params** :
| Param | Type | Description |
|-------|------|-------------|
| `include` | string[] | `"queue"`, `"system"`, `"history"`. Default : `["queue", "system"]` |
| `detail` | string | `"summary"` (défaut) ou `"full"` |
| `history_limit` | int | Max entrées history (défaut 5, max 20) |
| `history_offset` | int | Pagination (défaut 0) |

**Endpoints internes** : `GET /queue`, `GET /system_stats`, `GET /history`

**Usages courants** :
- `get_status()` → ComfyUI tourne ? GPU ok ?
- `get_status(include=["queue"])` → Job en cours ?
- `get_status(include=["history"], detail="full")` → Résultats/erreurs des derniers runs

---

## edit_graph

Modifications batch du workflow. C'est l'outil principal pour toute modification.

**Params** :
| Param | Type | Description |
|-------|------|-------------|
| `operations` | object ou object[] (requis) | Liste d'opérations |

### Opérations disponibles

**create** — Créer un node
```json
{"action": "create", "node_type": "KSampler", "ref": "ks", "pos_x": 500, "pos_y": 300, "title": "Mon Sampler", "place_in_view": true}
```
- `ref` : alias pour référencer dans les opérations suivantes du même batch
- `place_in_view: true` : positionne au centre du viewport, auto-offset horizontal si plusieurs creates

**delete** — Supprimer un ou plusieurs nodes
```json
{"action": "delete", "node_id": "5"}
{"action": "delete", "node_ids": ["5", "6", "7"]}
```

**move** — Déplacer un node
```json
{"action": "move", "node_id": "5", "x": 500, "y": 300}
{"action": "move", "node_id": "5", "relative_to": "3", "direction": "right", "gap": 50}
```
Directions : `"right"`, `"left"`, `"above"`, `"below"`. Gap défaut : 30px.

**resize** — Redimensionner un node
```json
{"action": "resize", "node_id": "5", "width": 300, "height": 200}
```

**set** — Modifier les propriétés/widgets d'un node
```json
{"action": "set", "node_id": "5", "property": "seed", "value": 42}
{"action": "set", "node_id": "5", "properties": {"seed": 42, "steps": 20, "cfg": 7.5}}
```

**connect** — Connecter deux nodes
```json
{"action": "connect", "from_node": "4", "from_slot": 0, "to_node": "6", "to_slot": 0}
```
Les slots sont des **indices** (0 = premier output/input). Utiliser `get_node_info` pour voir la correspondance nom → index.

**disconnect** — Déconnecter deux nodes
```json
{"action": "disconnect", "from_node": "4", "from_slot": 0, "to_node": "6", "to_slot": 0}
```

### Retour
String TOON avec status ok/failed pour chaque op, IDs créés, positions, collisions détectées.

### Bonnes pratiques
- Regrouper TOUTES les modifications dans UN seul appel
- Le système de `ref` permet de chaîner : créer avec `ref: "A"` puis utiliser `"A"` comme `node_id`
- Valider les `node_type` contre `get_node_types` avant de créer
- Après les ops, le système détecte les collisions automatiquement

---

## run

Lance le workflow ou interrompt la génération.

**Params** :
| Param | Type | Description |
|-------|------|-------------|
| `action` | string | `"queue"` (défaut) ou `"interrupt"` |
| `node_ids` | string ou string[] | Optionnel — valide que ces nodes existent avant de lancer |

**Endpoints internes** :
- Queue : `POST /claude-code/graph-command` → `get_workflow_api` puis `queue_prompt`
- Interrupt : `POST /interrupt`

**Retour** : `{status: "queued", prompt_id: "xxx"}` ou erreur.

**Important** :
- Le queuing passe par le frontend (utilise le `client_id` du browser) → les preview images s'affichent dans le browser de l'utilisateur
- `node_ids` ne fait que **valider** l'existence des nodes, PAS un run partiel
- Pour du batch headless, utiliser le REST API direct (voir `api-patterns.md`)

---

## view_image

Récupère une image depuis un node Preview/Save Image, retourne en base64.

**Params** :
| Param | Type | Description |
|-------|------|-------------|
| `node_id` | string | ID du node. Si omis, prend le premier node image trouvé |
| `image_index` | int | Index 0-based si plusieurs images (défaut 0) |

**Endpoints internes** : `get_workflow()` → cherche nodes image → `GET /history` → `GET /view?filename=&type=`

**Retour** : MCP content avec `type: "image"` (base64) + metadata.

**Supporte** : PNG, JPEG, WebP.

**Gotcha** : Le workflow doit avoir été RUN avant — le node doit avoir produit une image dans l'historique.

---

## center_on_node

Centre le viewport de l'utilisateur sur un node.

**Params** :
| Param | Type | Description |
|-------|------|-------------|
| `node_id` | string (requis) | ID du node |

**Utile pour** : guider l'utilisateur vers un node spécifique après une modification.

---

## search_custom_nodes

Recherche dans le registre ComfyUI (api.comfy.org).

**Params** :
| Param | Type | Description |
|-------|------|-------------|
| `query` | string | Terme de recherche |
| `status` | string | `"all"` (défaut), `"installed"`, `"not-installed"` |
| `limit` | int | Max résultats (défaut 10) |

**Retour** : `{total_matches, nodes: [{id, name, author, description, repository, installed, stars, downloads}]}`

**Note** : `status="installed"` scanne le filesystem local sans requêter l'API registry.

---

## install_custom_node

Clone un custom node **sur le VPS** via SSH (mode VPS) ou localement (mode dev). Mode VPS activé dès que `~/.comfyui-vps` existe avec `HOST` défini.

**Params** :
| Param | Type | Description |
|-------|------|-------------|
| `node_id` | string (requis) | ID du node, nom, ou URL git directe |

**Retour (VPS)** : `{status: "installed_with_deps"|"installed_no_deps"|"already_installed", node_id, repository, path, stdout_tail, message}`
**Retour (local)** : `{status: "installed"|"already_installed", path, message}`

**Comportement VPS (feat/vps-resilience)** :
- Clone `git clone --depth 1` dans `$COMFYUI_REMOTE_PATH/custom_nodes/<repo>` directement sur le VPS
- Si `requirements.txt` présent → **lance automatiquement** `pip install -r requirements.txt` avec `$COMFYUI_REMOTE_PIP` (ou auto-détection `$REMOTE_PATH/venv/bin/pip`)
- Validation regex `^[A-Za-z0-9._-]+$` sur le `repo_name` (anti-injection via registry)
- Timeout : 10 minutes (clone + pip install combinés)
- **Toujours enchaîner avec `restart_comfyui()`** pour charger le node

---

## update_custom_node

`git pull` dans un custom node installé. En mode VPS exécuté à distance via SSH.

**Params** :
| Param | Type | Description |
|-------|------|-------------|
| `node_id` | string (requis) | Nom exact du dossier dans `custom_nodes/` |

**Retour** : `{status: "updated"|"up_to_date", node_id, path, stdout_tail, message}`

**Important** :
- Même validation regex que `install_custom_node`
- Échoue si le node n'est pas un repo git (`NOT_A_GIT_REPO`)
- Timeout : 3 minutes
- Restart ComfyUI via `restart_comfyui()` pour charger la nouvelle version

---

## uninstall_custom_node

Supprime le dossier d'un custom node.

**Params** :
| Param | Type | Description |
|-------|------|-------------|
| `node_id` | string (requis) | ID ou nom du dossier |

**Gotcha** : Matching partiel — `"comfy"` peut matcher n'importe quel dossier contenant "comfy". Être précis.

**Nécessite un `restart_comfyui()`** pour que ComfyUI oublie le node.

---

## restart_comfyui

**Nouveau (feat/vps-resilience).** Redémarre ComfyUI sur le VPS via SSH et attend qu'il revienne online. Mode VPS uniquement.

**Params** : aucun

**Retour (ready)** : `{status: "ready", seconds, ssh_rc, ssh_stderr_preview}`
**Retour (timeout)** : `{status: "timeout", seconds: 60, ssh_rc, ssh_stderr, hint}`
**Retour (erreur config)** : `{error: "COMFYUI_RESTART_CMD is not set..."}` avec exemple copiable

**Prérequis** : `COMFYUI_RESTART_CMD` défini dans `~/.comfyui-vps`. Pas de fallback deviné (les layouts SimplePod/RunPod/GPUhub diffèrent trop). Exemple canonique :
```bash
COMFYUI_RESTART_CMD='pkill -f "python.*main.py" || true; sleep 2; cd /workspace/ComfyUI && setsid nohup python main.py --listen 0.0.0.0 --port 8188 >comfyui.log 2>&1 </dev/null & disown'
```

**Comportement** :
1. `_ssh_exec(cfg, $COMFYUI_RESTART_CMD, timeout=30)` — le `setsid nohup ... </dev/null & disown` doit rendre la main vite
2. Reset du cooldown `_service_down_until`
3. Poll `/system_stats` toutes les 2s jusqu'à 60s. Respawn le tunnel si nécessaire pendant le poll.
4. Purge `COMFYUI_URL` pour que les appels suivants re-résolvent l'état

**Quand l'utiliser** :
- Après `install_custom_node` ou `update_custom_node` (obligatoire pour charger les nodes)
- Après install d'une extension qui modifie le routing ComfyUI
- Quand le process est hung (boucle infinie dans un node custom)

**Quand NE PAS l'utiliser** :
- Pendant une génération active (tue le process)
- En mode local / dev Mac (retourne une erreur)

---

## download_model

Télécharge un modèle dans le bon dossier ComfyUI/models/.

**Params** :
| Param | Type | Description |
|-------|------|-------------|
| `url` | string (requis) | URL HuggingFace, CivitAI, directe, ou shorthand HF (`user/repo/file.safetensors`) |
| `model_type` | string (requis) | Dossier destination : `checkpoint`, `lora`, `vae`, `controlnet`, `clip`, `clip_vision`, `unet`, `diffusion_models`, `text_encoders`, `upscale_models`, `embeddings`, `hypernetworks`, `ipadapter`, `instantid`, `insightface`, `pulid`, `animatediff` |
| `filename` | string | Override du nom de fichier |
| `hf_token` | string | Token HF pour les modèles gated |
| `subfolder` | string | Sous-dossier dans le dossier model_type |

**Méthodes de download** (dans l'ordre) :
1. HuggingFace : `huggingface-cli download` (nécessite `huggingface_hub[cli]`)
2. wget → curl → urllib (fallback chain)

**Timeouts** : HF 10 min, wget/curl 30 min

**Gotchas** :
- Vérifie si le fichier existe déjà avant de télécharger
- HF gated : retourne une erreur spécifique avec URL pour accepter les conditions
- CivitAI : nécessite l'URL API directe, pas la page du modèle
- Pour les très gros fichiers (>20 GB), préférer `aria2c` via SSH direct
