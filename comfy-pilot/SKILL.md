---
name: comfy-pilot
description: "Pilote ComfyUI en remote via le MCP Comfy Pilot (27 outils). Utilise ce skill quand l'utilisateur mentionne ComfyUI, workflow, nodes, piloter l'UI, modifier un prompt, changer un sampler, ajouter/supprimer un node, connecter des nodes, lancer une generation, voir le resultat, telecharger un modele, installer un custom node, redemarrer ComfyUI, changer de pod, LTX, LoRA, checkpoint, VAE, text encoder, image-to-video, text-to-image, diffusion, ou toute tache de generation d'image/video avec IA. Aussi quand il dit 'modifie le workflow', 'change le prompt', 'lance la generation', 'montre-moi le resultat', 'ajoute un node', 'telecharge ce modele', 'restart ComfyUI', 'nouveau pod'."
---

# ComfyUI Pilot — MCP Remote

Pilote ComfyUI en remote via le MCP **Comfy Pilot** (27 outils, fork FastMCP avec recovery auto). Le MCP server tourne **localement sur le Mac**, connecté à ComfyUI via un tunnel SSH vers le VPS. Les modifications se reflètent en temps réel dans le browser de l'utilisateur. Depuis la branche `feat/vps-resilience` le MCP recover tout seul d'un tunnel mort et d'un changement de pod — Leo n'a qu'à éditer `~/.comfyui-vps` et `/reconnect` le MCP n'est même plus nécessaire.

## Règles critiques — TOUJOURS respecter

### 1. Knowledge MCP d'abord
AVANT de commencer toute tâche ComfyUI, chercher dans la base de connaissances avec `knowledge_search("terme pertinent")`. La base contient les erreurs déjà rencontrées, les configurations validées, et les gotchas spécifiques aux nodes/modèles. Sans cette étape, on refait les mêmes erreurs à chaque session — c'est arrivé plusieurs fois et ça a coûté des heures.

### 2. Vérifier l'inventaire avant de construire
Avant de créer un workflow, vérifier que chaque node et modèle existe réellement :
- Nodes : `get_node_types(search="nom_node")`
- Modèles : `get_status(include=["system"])` ou REST `/object_info`

Si quelque chose manque, le dire AVANT de construire. Construire un workflow avec des nodes/modèles absents produit des erreurs silencieuses ou des crashes au runtime — c'est du temps perdu pour tout le monde.

### 3. Toujours vérifier, jamais deviner
Les noms de paramètres dans les templates, docs, et même la mémoire divergent souvent de l'API réelle. Seul `get_node_info(node_id)` — qui appelle `/object_info` — dit la vérité. Ce problème est systémique dans ComfyUI : les noms changent entre versions, entre docs et implémentation.
- Vérifier le nom de node avec `get_node_types` avant de créer
- Vérifier les noms de paramètres avec `get_node_info` avant de set
- Vérifier les indices de slots (inputs/outputs) avant de connecter
- Divergences fréquentes :
  - `denoise_strength` → c'est `denoise`
  - `resize_type.crop` → c'est `crop`
  - `SimpleMath+` → dans `ComfyUI_essentials` (cubiq), PAS ComfyMath

### 4. Construire étape par étape
Un workflow complexe construit d'un bloc échoue de façon opaque — impossible de savoir quel node pose problème. Construire incrémentalement permet d'isoler les erreurs :
1. Planifier le pipeline (étapes, modèles, nodes)
2. Vérifier que tout existe (inventaire)
3. Construire et tester chaque étape avant de passer à la suivante
4. Quand un step échoue → STOP, rapporter l'erreur complète avec le contexte, ne PAS tenter de fix aveugle

### 5. Récupération d'erreurs
Chaque type d'erreur a une cause et un fix spécifique — ne pas deviner, matcher le pattern :
- **504 Gateway Timeout** : le polling HTTP de Comfy Pilot timeout quand le browser perd le focus ou le GPU est surchargé. Le MCP retry 2x automatiquement (1s/2s backoff). Si ça persiste → garder l'onglet ComfyUI au premier plan dans le browser, ou basculer sur REST API directe via SSH
- **Connection refused** : tunnel SSH mort ou changement de pod. Le MCP recover tout seul depuis `feat/vps-resilience` : 1 tentative de rebuild du tunnel, probe `/system_stats`, retry la requête. Si la recovery échoue → vérifier que le VPS est up (`nc -zv $HOST $PORT`) et que `~/.comfyui-vps` pointe sur le bon pod
- **OOM (Out of Memory)** : le modèle + la résolution dépassent la VRAM → réduire résolution, utiliser fp8, ajouter `--lowvram`
- **Node introuvable** : le custom node n'est pas installé ou ComfyUI n'a pas été restart après install → `install_custom_node` puis `restart_comfyui` (nouveau tool)
- **Modèle manquant** : mauvais dossier (diffusion_models vs checkpoints vs loras/subfolder) → vérifier le chemin exact attendu par le node loader
- **Format workflow** : Frontend (nodes array + links) ≠ API (flat dict class_type + inputs) → convertir avant de soumettre en headless

### 6. Règles VPS
- Jamais lancer une 2ème instance ComfyUI — le port mapping VPS est fixe, une 2ème instance sur un autre port est invisible
- RTX 5090 = Blackwell = sm_120 → PyTorch cu128 minimum, sinon "no kernel image is available"
- Reboot d'abord, hack après — Docker PID 1 est intouchable (pas de kill, pas de ptrace)
- Vérifier le port mapping AVANT de démarrer — lire `/etc/simplepod/*.json`
- **Handover de pod** : quand Leo change de pod (nouveau SimplePod/GPUhub), éditer `~/.comfyui-vps` avec les nouvelles creds et c'est tout. Le MCP pick-up le changement au prochain appel (hot-reload via `load_vps_config()`). Pas besoin de restart le MCP server ni Claude Code
- **Restart ComfyUI** : utiliser `restart_comfyui()` (nouveau tool). Requiert `COMFYUI_RESTART_CMD` dans `~/.comfyui-vps`. Le tool SSH-exec la commande, puis poll `/system_stats` jusqu'à 60s. Idéal après `install_custom_node` ou `update_custom_node`

### 7. Recherches — full dump, PAS de résumé
Quand Leo demande de chercher un workflow, un modèle, une solution à un bug (via `knowledge_search`, `omnisearch`, `github_search`, `get_node_types`, `get_node_info`, etc.), **présenter TOUTES les infos utiles trouvées** — URLs, descriptions, catégories, tailles, tags, dates. Pas de "3 candidats sérieux" quand t'en as trouvé 15. Leo filtre lui-même.

- Structurer en tableaux markdown quand y a plusieurs résultats comparables
- Inclure IDs CivitAI, URLs HuggingFace, noms de fichiers exacts, node class names
- Si 30 résultats bruts → présenter les 10-15 pertinents avec desc complète, pas 3 bullet points
- La recherche coûte du temps, garder tout ce qui peut aider (même "second-best" options)
- Règle parallèle : pour les recherches web, **toujours `omnisearch` MCP** (jamais WebSearch/WebFetch natif) — cf. `~/.claude/CLAUDE.md`
- Quand le use case est ambigu → lancer le skill `deep-research` plutôt que 3 omnisearch vite fait

## Architecture

```
Mac (Claude Code + mcp_server.py local)
        ↓ HTTP
  localhost:8188 ─── SSH tunnel (auto-healing) ───→ VPS:$COMFYUI_PORT (ComfyUI)
                                                          ↕ WebSocket
                                                    Browser (UI que Leo voit)
```

Le MCP server tourne **LOCALEMENT sur le Mac** (venv `.venv/` à `~/Desktop/comfyui/project/comfy-pilot-fork/`). Le wrapper bash `~/.claude/comfyui-mcp-wrapper.sh` amorce le tunnel SSH au cold start, et le MCP Python recover tout seul par la suite si le tunnel meurt.

UN SEUL Claude Code, UN SEUL ComfyUI. Les credentials VPS sont dans `~/.comfyui-vps` (jamais hardcodés ici).

### Schéma `~/.comfyui-vps`
```bash
HOST=<ip-ou-hostname>
PORT=<ssh-port>
PASSWORD=<ssh-password>
COMFYUI_PORT=8188                   # port ComfyUI côté VPS
COMFYUI_REMOTE_PATH=/workspace/ComfyUI   # optionnel — chemin ComfyUI sur le VPS
COMFYUI_REMOTE_PIP=                 # optionnel — pip binary (auto: $REMOTE_PATH/venv/bin/pip)
COMFYUI_RESTART_CMD='pkill -f "python.*main.py" || true; sleep 2; cd /workspace/ComfyUI && setsid nohup python main.py --listen 0.0.0.0 --port 8188 >comfyui.log 2>&1 </dev/null & disown'
```
Changer de pod = éditer ce fichier. Le MCP re-source via `bash -c` à chaque recovery.

## Boucle de travail fondamentale

Chaque interaction suit ce cycle :

```
1. get_status          → Vérifier que ComfyUI tourne
2. get_workflow        → Lire le workflow live du browser
3. summarize_workflow  → Comprendre la structure
4. get_node_info       → VALIDER les params avant toute modification
5. edit_graph          → Modifier (batch d'opérations)
6. run                 → Lancer la génération
7. get_status          → Poll jusqu'à complétion
8. view_image          → Voir le résultat
```

**REGLE D'OR : Toujours valider avant de modifier.** Les noms de paramètres dans les templates, docs et mémoire sont souvent faux. Seul `get_node_info` (qui appelle `/object_info`) dit la vérité.

## Les 27 outils MCP

Les plus utilisés sont listés ici. Référence complète dans `references/mcp-tools.md`.

### Lecture

| Outil | Usage | Quand |
|-------|-------|-------|
| `get_workflow` | Workflow complet (nodes, connexions, widgets) | Comprendre l'état actuel |
| `summarize_workflow` | Résumé compact TOON + détection collisions | Vue d'ensemble rapide |
| `visualize_workflow` | Diagramme Mermaid du workflow | Schéma global, data flow |
| `get_node_info` | Détails d'UN node (type, inputs, connexions, widgets) | **AVANT chaque edit_graph** |
| `get_node_types` | Chercher les types de nodes disponibles | Trouver quel node utiliser |
| `get_status` | Queue, GPU, VRAM, historique | Vérifier état + poll résultats |
| `health_check` | Connectivité ComfyUI + plugin + GPU | Diagnostic premier niveau |
| `validate_workflow` | Détecte red nodes, inputs manquants, connexions cassées | Avant run |
| `repair_workflow` | Suggère des remplacements pour les nodes cassés | Après workflow import |
| `get_model_compatibility` | Vérifie cohérence checkpoint/LoRA/VAE (même famille) | Avant run, éviter mix SD1.5/Flux |
| `suggest_settings` | Sampler/steps/CFG optimaux pour le checkpoint chargé | Avant run |
| `identify_model_family` | Famille d'un modèle depuis son filename | Validation LoRA/checkpoint |
| `get_embeddings` | Liste des textual inversions installés | Construction de prompt |

### Action

| Outil | Usage | Quand |
|-------|-------|-------|
| `edit_graph` | Batch : créer, supprimer, déplacer, connecter, modifier nodes | Toute modification du workflow |
| `run` | Lancer le workflow ou interrompre | Générer |
| `view_image` | Récupérer image base64 d'un node Preview/Save | Voir le résultat |
| `list_output_images` | Lister les outputs récents | Browser d'historique |
| `workflow_from_image` | Extraire le workflow embarqué dans un PNG | Reproduire un résultat passé |
| `upload_image` | POST d'une image vers ComfyUI (img2img, ControlNet) | Fournir une ref |
| `center_on_node` | Centrer le viewport de l'utilisateur sur un node | Navigation UI, debug collab |
| `clear_vram` | Free la VRAM (unload models cachés) | Avant gros modèle, OOM |

### Gestion (install / update / restart)

| Outil | Usage | Quand |
|-------|-------|-------|
| `search_custom_nodes` | Chercher dans le registre ComfyUI | Trouver un node à installer |
| `install_custom_node` | Clone + `pip install -r requirements.txt` **sur le VPS** via SSH | Ajouter une fonctionnalité |
| `update_custom_node` | `git pull` **sur le VPS** via SSH | Mettre à jour un node |
| `uninstall_custom_node` | Supprimer un custom node | Nettoyage |
| `restart_comfyui` | **Nouveau.** SSH-exec `COMFYUI_RESTART_CMD` + poll jusqu'à ready | Après install/update custom node |
| `download_model` | Télécharger depuis HF, CivitAI, URL directe | Ajouter un modèle |

## Pattern 1 : Valider avant d'éditer

Voir Règle 3 ci-dessus. Voici un exemple concret du flow :

```
1. get_node_info(node_id="3")           → voir les vrais noms d'inputs
2. Lire la réponse : inputs = {denoise: 0.5, steps: 20, ...}
3. edit_graph → set node_id=3 property="denoise" value=0.7
```

Divergences supplémentaires (LTX 2.3) :
- `ResizeImageMaskNode` : `resize_type.crop` (pas `crop`), `scale_method` (pas `interpolation`)
- `LTXVPreprocess` : `img_compression` (pas `num_latent_frames`)
- `LTXVImgToVideoInplace` : `strength` (pas `image_denoise_strength`)

## Pattern 2 : Édition batch avec `edit_graph`

`edit_graph` accepte un array d'opérations exécutées séquentiellement. Le système de `ref` permet de chaîner :

```json
{
  "operations": [
    {"action": "create", "node_type": "KSampler", "ref": "sampler", "place_in_view": true},
    {"action": "set", "node_id": "sampler", "properties": {"seed": 42, "steps": 20}},
    {"action": "connect", "from_node": "5", "from_slot": 0, "to_node": "sampler", "to_slot": 0}
  ]
}
```

### Actions disponibles

| Action | Params clés | Notes |
|--------|------------|-------|
| `create` | `node_type`, `ref?`, `pos_x?`, `pos_y?`, `title?`, `place_in_view?` | `ref` = alias pour les ops suivantes |
| `delete` | `node_id` ou `node_ids[]` | |
| `move` | `node_id`, `x?`, `y?` OU `relative_to`, `direction`, `gap?` | `gap` défaut 30px |
| `resize` | `node_id`, `width?`, `height?` | |
| `set` | `node_id`, `property`, `value` OU `properties: {k: v}` | Params = widget values du node |
| `connect` | `from_node`, `from_slot`, `to_node`, `to_slot` | Slots = indices (int) |
| `disconnect` | `from_node`, `from_slot`, `to_node`, `to_slot` | |

### Bonnes pratiques
- **Batch over séquentiel** : regrouper toutes les modifications dans UN seul appel edit_graph
- **`place_in_view: true`** sur les create → auto-positionne sans overlap
- **Valider le `node_type`** contre `get_node_types` avant de créer — typo = erreur silencieuse
- **Slots sont des indices** : 0 = premier output/input, 1 = deuxième, etc. Utiliser `get_node_info` pour voir les noms/types

## Pattern 3 : Lancer et suivre

```
1. run(action="queue")
   → Retourne {status: "queued", prompt_id: "xxx"}

2. get_status(include=["queue"], detail="full")
   → Voir si running ou terminé
   → Poll toutes les 3-5s pour les vidéos longues

3. view_image()
   → Récupère l'image du premier node Preview/Save trouvé
   → Ou view_image(node_id="42") pour un node spécifique
```

Pour interrompre : `run(action="interrupt")`

**Timeouts indicatifs :**
- Image (t2i) : 2-30s
- Vidéo LTX 2.3 : 3-10 min
- Upscale : 30s-5 min

## Pattern 4 : Découverte de modèles

Avant de construire ou modifier un workflow, vérifier les modèles disponibles :

```
get_node_types(search="CheckpointLoader", fields=["inputs"])
→ Liste des checkpoints installés dans le dropdown

get_node_types(search="LoraLoader", fields=["inputs"])
→ Liste des LoRAs avec leurs sous-dossiers
```

Pour télécharger un modèle manquant :
```
download_model(
  url="Lightricks/LTX-2.3/ltx-2.3-22b-dev.safetensors",
  model_type="checkpoint",
  hf_token="hf_xxx"  # Si modèle gated
)
```

## Pattern 5 : Résolution de modèles manquants

Quand un workflow échoue pour modèle manquant :

1. **Identifier** : lire l'erreur ou checker les nodes loader dans le workflow
2. **Chercher** : vérifier les MarkdownNote du workflow pour les URLs HuggingFace
3. **Convertir** : `/blob/main/` → `/resolve/main/` pour download direct
4. **Confirmer** avec l'utilisateur avant de télécharger (fichiers souvent >10 GB)
5. **Télécharger** via `download_model` ou `aria2c` via SSH pour les très gros fichiers
6. ComfyUI détecte automatiquement les nouveaux modèles — pas de restart nécessaire (en général)

## Pattern 6 : Bypass conditionnel de nodes

Au lieu de mettre un paramètre à 0 (ex: LoRA strength=0), retirer complètement le node et rewirer :

```json
{
  "operations": [
    {"action": "disconnect", "from_node": "5", "from_slot": 0, "to_node": "6", "to_slot": 0},
    {"action": "delete", "node_id": "5"},
    {"action": "connect", "from_node": "4", "from_slot": 0, "to_node": "6", "to_slot": 0}
  ]
}
```

C'est plus propre que strength=0 : pas d'overhead GPU, pas d'effets de bord.

## Convention de nommage des outputs

Format : `YYYYMMDD_descriptive-slug`
- Images : `20260410_portrait-medieval`
- Vidéos : `video/20260410_motion-track-dragon`

ComfyUI ajoute automatiquement `_00001_` etc. pour les numéros de frames.

## Gotchas critiques

1. **Cache object_info** : TTL de 5 min. Après install d'un custom node + `restart_comfyui`, le cache peut encore mémoriser l'ancien état → attendre 5 min ou respawner le MCP (`/reconnect`)
2. **view_image nécessite un run préalable** : le node doit avoir produit une image (dans l'historique)
3. **install_custom_node → restart_comfyui obligatoire** : le clone + pip install se fait directement sur le VPS via SSH (depuis `feat/vps-resilience`), mais les nodes ne sont chargés qu'au démarrage de ComfyUI. Toujours enchaîner `install_custom_node(...)` → `restart_comfyui()` — sans ça les nouveaux nodes sont invisibles
4. **`restart_comfyui` requiert `COMFYUI_RESTART_CMD`** dans `~/.comfyui-vps`. Sans ce champ le tool retourne une erreur-exemple. La commande diffère entre SimplePod/RunPod/GPUhub — ne jamais la deviner
5. **Format frontend ≠ format API** : `get_workflow` retourne le format frontend (nodes array + links). Le MCP `run` utilise le format frontend (via le plugin browser). Pour soumettre en batch headless, il faut le format API — lire `references/api-patterns.md`
6. **Matching partiel uninstall** : `uninstall_custom_node("comfy")` peut matcher n'importe quel dossier contenant "comfy" — être précis
7. **Un seul ComfyUI** : ne JAMAIS lancer une 2ème instance sur un autre port (le port mapping VPS est fixe)
8. **Logs de recovery** : les messages `[comfy-pilot:recover]` apparaissent sur stderr du MCP, pas dans la réponse du tool. Pour debug un tunnel capricieux, regarder le terminal où Claude Code tourne, ou filtrer les logs de session
9. **Connection refused au premier call après un `/reconnect`** : le wrapper bash amorce le tunnel au cold start. Si ça échoue, le premier tool-call échoue aussi mais déclenche la recovery Python — le 2e call devrait passer. Si le 2e échoue aussi, c'est que le VPS lui-même est down

## Pipelines prouvés

Pour les détails complets des pipelines (nodes, connexions, paramètres exacts), lire `references/pipelines.md`.

### LTX 2.3 IC-LoRA Motion Track Control
- **Usage** : Vidéo avec contrôle de mouvement (trajectoires dessinées)
- **Modèles** : checkpoint 43GB + Gemma 3 text encoder 23GB + 2 LoRAs
- **Temps** : ~3-10 min selon résolution/frames
- **Installé sur** : VPS SimplePod actuel

### Z-Image Turbo (Text to Image)
- **Usage** : Génération d'image rapide (~2s)
- **Modèles** : z_image_turbo_bf16 + qwen_3_4b CLIP + ae VAE
- **Pas installé** sur le VPS actuel — pour référence

## Script de validation

Pour valider un workflow JSON avant soumission (vérifie que chaque node existe et que les paramètres sont corrects) :
```bash
# Local (tunnel actif)
python3 scripts/validate_workflow.py workflow.json

# Via SSH sur le VPS
sshpass -p PASS ssh -p PORT root@IP "python3 /tmp/validate_workflow.py /path/to/workflow.json"
```
Le script est dans `scripts/validate_workflow.py`. Il compare chaque `class_type` et chaque paramètre contre l'API `/object_info` de ComfyUI — c'est la source de vérité absolue.

## Quand utiliser le REST API direct au lieu du MCP

Lire `references/api-patterns.md` pour ces cas :
- **Batch massif** (>10 jobs) : submit-all-then-poll via REST est plus efficace
- **Upload d'images** : POST `/upload/image` (pas couvert par le MCP)
- **Téléchargement d'outputs** : GET `/view?filename=X&type=output` pour sauvegarder localement
- **Validation avancée** : GET `/object_info/{NodeType}` direct pour des queries complexes

Ces appels REST se font via SSH :
```bash
sshpass -p 'PASS' ssh -p PORT root@IP "curl -s http://localhost:8188/endpoint"
```

## Workflow de debug

Quand quelque chose ne marche pas :

1. `get_status` → ComfyUI tourne ? GPU ok ? Queue bloquée ?
2. `get_status(include=["history"], detail="full")` → Dernier run a des erreurs ?
3. `get_workflow` → Le workflow est-il valide ?
4. `get_node_info(node_id="X")` → Le node problématique a les bons params ?
5. Si custom node manquant → `search_custom_nodes` → `install_custom_node` → restart ComfyUI
6. Si modèle manquant → `download_model` ou aria2c via SSH
