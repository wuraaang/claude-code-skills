---
name: cronmaster
description: Pilote CronMaster fork sur elcrackito (192.168.1.24:3000) via API REST. Utilise ce skill quand l'utilisateur mentionne un cron job, une automatisation programmée, ajouter/modifier/supprimer un job, "Run now" un job, débugger un job qui fail, planifier une tâche récurrente, ou interagir avec l'interface Cronmaster. Aussi quand il dit "ajoute le briefing prospection 8h", "supprime le job X", "pourquoi le job Y a planté", "modifie le schedule", "lance le job maintenant", "automatise X chaque jour/semaine" — même sans mentionner explicitement Cronmaster.
---

# Cronmaster — pilotage API REST

Cronmaster est un fork privé déployé sur elcrackito qui gère les cron jobs Linux via une UI web + une API REST. Leo visualise dans l'UI ; Claude (toi) crée/modifie/exécute via l'API. Rien à toucher dans l'UI sauf debug visuel.

## 1. Pré-requis

**Charge d'abord le skill `minipc`** pour la connexion SSH (sshpass + IP + credentials labedan). Sans lui, tu ne peux pas récupérer le mot de passe AUTH_PASSWORD.

## 2. Récupérer le AUTH_PASSWORD

```bash
sshpass -p '1234' ssh -o StrictHostKeyChecking=no labedan@192.168.1.24 \
  'grep "^AUTH_PASSWORD=" /home/labedan/cronmaster-fork/.env | cut -d= -f2-'
```

Stocke la valeur dans une variable shell pour la suite (`PWD_VAL=$(...)`). Le `.env` est en chmod 600, gitignored.

## 3. Auth API (login + cookie session)

Tous les autres endpoints exigent une session. Login d'abord, sauvegarde du cookie, puis tu envoies `-b /tmp/cm.cookies` sur chaque requête suivante.

```bash
PWD_VAL=$(sshpass -p '1234' ssh -o StrictHostKeyChecking=no labedan@192.168.1.24 \
  'grep "^AUTH_PASSWORD=" /home/labedan/cronmaster-fork/.env | cut -d= -f2-')

curl -s -c /tmp/cm.cookies -X POST http://192.168.1.24:3000/api/auth/login \
  -H "Content-Type: application/json" \
  -d "{\"password\":\"$PWD_VAL\"}"
# → {"success":true,"message":"Login successful"}
```

Tu peux faire ces 2 commandes depuis le mac local OU via SSH sur elcrackito — les deux marchent. Depuis le mac c'est plus rapide (pas de double round-trip).

## 4. Endpoints REST disponibles

| Méthode | Path | Usage | Body / params |
|---|---|---|---|
| POST   | `/api/auth/login`             | Login (toujours en premier)            | `{password}` |
| GET    | `/api/cronjobs`               | Lister tous les jobs                    | — |
| GET    | `/api/cronjobs/[id]`          | Détail d'un job                         | — |
| POST   | `/api/cronjobs`               | **CRÉER** un job (custom fork — voir §6) | `{schedule,command,comment,user,logsEnabled}` |
| PATCH  | `/api/cronjobs/[id]`          | Modifier (body partial)                 | toute combinaison des champs ci-dessus |
| DELETE | `/api/cronjobs/[id]`          | Supprimer un job                        | — |
| GET    | `/api/cronjobs/[id]/execute`  | **Run Now** (exec async)                | retourne `{runId}` |
| GET    | `/api/scripts`                | Lister scripts                          | — |
| GET    | `/api/system-stats`           | Métriques système                       | — |
| GET    | `/api/logs/stream?runId=...`  | SSE stream des logs d'une exec          | — |

**Exemples copy-paste :**

```bash
# Lister les jobs
curl -s -b /tmp/cm.cookies http://192.168.1.24:3000/api/cronjobs | jq

# Run Now du job id=dd3g-sc1r
curl -s -b /tmp/cm.cookies http://192.168.1.24:3000/api/cronjobs/dd3g-sc1r/execute

# Modifier le schedule
curl -s -b /tmp/cm.cookies -X PATCH http://192.168.1.24:3000/api/cronjobs/dd3g-sc1r \
  -H "Content-Type: application/json" \
  -d '{"schedule":"0 10 * * 0"}'

# Supprimer
curl -s -b /tmp/cm.cookies -X DELETE http://192.168.1.24:3000/api/cronjobs/dd3g-sc1r
```

## 5. Conventions OBLIGATOIRES (à JAMAIS oublier)

Ces conventions ont été validées en live sur le job muscu hebdo. Les briser = job qui ne tourne pas ou paths cassés.

- **Timezone Paris** : tout script métier dans `/home/labedan/automations/` doit faire `export TZ='Europe/Paris'` au début. Cronmaster lit et exécute sur l'horloge système, qui est en UTC sur elcrackito.
- **User crontab = `root`** : c'est l'override `HOST_CRONTAB_USER=root` du `docker-compose.override.yml` (Cronmaster gère le crontab root du host). Donc dans le body du POST : `"user": "root"`. Ne mets JAMAIS `"labedan"` — il y a un autre crontab labedan réservé à `@reboot kensei`, ne le touche pas.
- **Command pattern** : toujours `sudo -u labedan bash /home/labedan/automations/<domain>/<script>.sh`. Le `sudo -u labedan` switch user pour que `$HOME` résolve vers `/home/labedan/` (sinon `~/.claude/`, `~/agent/`, etc. cassent). Le `labedan` user a sudo NOPASSWD configuré.
- **Logging = TOUJOURS ON** : `"logsEnabled": true`. Sans logs, débugger un fail = plonger en SSH dans `data/logs/`. Avec logs, l'UI te montre tout.
- **Comment court FR explicatif** : ex: `"muscu-review hebdo dimanche 9h"`, `"backup ~/.claude weekly"`. Sert à Leo pour s'y retrouver dans l'UI (1 ligne sous le nom du job).

## 6. Pièges connus

- **POST /api/cronjobs upstream RETIRÉ** : le maintainer fccview a volontairement retiré l'endpoint POST pour forcer la création via UI. **NOTRE FORK l'a réexposé** dans `app/api/cronjobs/route.ts` (commit 4a6eddd, wraps la server action `createCronJob`). Donc POST marche chez nous, échouerait sur upstream `:latest`.
- **`cron-log-wrapper.sh`** : Cronmaster wrap automatiquement chaque commande dans `/home/labedan/cronmaster-fork/data/cron-log-wrapper.sh "<id>" <command>`. C'est NORMAL — tu vois ça dans `crontab -l -u root`, pas un bug. Ça assure la capture des logs vers `data/logs/<id>/`.
- **Bug #94 (logs disparaissent au refresh)** : non reproduit chez nous, c'est probablement un bug de config volume Docker upstream. Si jamais ça arrive : vérifier que `docker-compose.override.yml` monte bien `./data:/app/data` en bind mount (`docker inspect cronmaster-fork --format '{{json .Mounts}}'`).
- **Pas de validation cron syntax côté API** : si tu envoies `"0 25 * * *"` (heure invalide), l'API accepte mais le job ne tournera jamais. Teste ton expression cron sur https://crontab.guru avant.
- **Response du POST** : si `success: false`, lis `message` ET `details` du body. Ex: `Schedule is required`, `Selected script not found`, etc.

## 7. Workflow standard "ajouter une nouvelle automatisation"

Pattern type : Leo dit "ajoute un job qui fait X chaque [périodicité]".

1. **Écrire le script métier** dans `/home/labedan/automations/<domain>/<nom>.sh` (via SSH + heredoc/`cat >`). Toujours :
   - Shebang `#!/usr/bin/env bash` + `set -euo pipefail`
   - `source $LIB_DIR/secrets.env` + `source $LIB_DIR/error_handler.sh` (auto-notif Telegram en cas de fail)
   - `export TZ='Europe/Paris'`
   - Log via `tee -a $LOG_DIR/<nom>.log`
   - Notification finale via `bash $LIB_DIR/telegram.sh "message"`
2. **Tester en SSH manuellement** : `bash /home/labedan/automations/<domain>/<nom>.sh` doit réussir et envoyer le Telegram en <60 sec.
3. **POST le job via API** :
   ```bash
   curl -s -b /tmp/cm.cookies -X POST http://192.168.1.24:3000/api/cronjobs \
     -H "Content-Type: application/json" \
     -d '{
       "schedule": "<expression cron>",
       "command": "sudo -u labedan bash /home/labedan/automations/<domain>/<nom>.sh",
       "comment": "<description courte FR>",
       "user": "root",
       "logsEnabled": true
     }'
   # → {"success":true,"message":"Cron job created successfully"}
   ```
4. **Récupérer l'id** : `curl -s -b /tmp/cm.cookies http://192.168.1.24:3000/api/cronjobs | jq '.data[-1].id'`
5. **Run Now pour valider end-to-end** : `curl -s -b /tmp/cm.cookies http://192.168.1.24:3000/api/cronjobs/<id>/execute` → vérifier que Leo reçoit le Telegram dans <60 sec.

## 8. Workflow standard "modifier un job existant"

PATCH avec body partial — n'envoie que les champs qui changent.

```bash
# Changer schedule
curl -s -b /tmp/cm.cookies -X PATCH http://192.168.1.24:3000/api/cronjobs/<id> \
  -H "Content-Type: application/json" \
  -d '{"schedule":"30 8 * * 1-5"}'

# Pause un job (sans le supprimer)
curl -s -b /tmp/cm.cookies -X PATCH http://192.168.1.24:3000/api/cronjobs/<id> \
  -H "Content-Type: application/json" \
  -d '{"paused":true}'
```

## 9. Debug "mon job ne tourne pas"

Quand Leo dit "le job X a pas tourné" / "j'ai pas reçu le message" / "ça a planté", vérifier dans cet ordre (~2 min) :

1. **Logs Cronmaster du dernier run** (le plus rapide) :
   ```bash
   sshpass -p '1234' ssh labedan@192.168.1.24 \
     'ls -t /home/labedan/cronmaster-fork/data/logs/<id>/*.log | head -1 | xargs tail -50'
   ```
2. **Log local du script métier** (capture les `set -x` et echo) :
   ```bash
   sshpass -p '1234' ssh labedan@192.168.1.24 \
     'tail -50 /home/labedan/automations/logs/<nom>.log'
   ```
3. **Crontab root** (vérifier que le job est bien là, pas paused, schedule correct) :
   ```bash
   sshpass -p '1234' ssh labedan@192.168.1.24 \
     'echo "1234" | sudo -S crontab -l -u root | grep <nom-ou-id>'
   ```
4. **Logs du conteneur Cronmaster** (rare, pour bugs Cronmaster lui-même) :
   ```bash
   sshpass -p '1234' ssh labedan@192.168.1.24 \
     'docker logs cronmaster-fork --tail 30'
   ```

Bonus : `GET /api/cronjobs/<id>` retourne `latestExitCode` et `hasHistoricalFailures` dans `logError`. C'est un quick-look avant de plonger dans les logs.

## 10. Récapitulatif coordonnées

- **UI** : http://192.168.1.24:3000 (LAN only)
- **Repo GitHub** : https://github.com/wuraaang/cronmaster (privé, tag stable `v0.1-leo`)
- **Code source sur elcrackito** : `/home/labedan/cronmaster-fork/`
- **Scripts métier** : `/home/labedan/automations/{lib,logs,muscu,...}`
- **Mémoire de référence** : `~/.claude/projects/-Users-leolabedan/memory/project_cronmaster.md` (à lire si tu as besoin de détails non couverts ici, ex: historique du fork, raisons des choix techniques)
- **Job actif au moment de la création de ce skill** : `dd3g-sc1r` (muscu-review, dimanche 9h Paris)

## Si tu bloques

- Pour tout détail tech non listé ici : `~/.claude/projects/-Users-leolabedan/memory/project_cronmaster.md`
- Pour la doc API complète : `/home/labedan/cronmaster-fork/API.md` (lisible via SSH)
- Pour tester l'API en mode batch : `node /home/labedan/cronmaster-fork/test-api.js http://192.168.1.24:3000` (script upstream officiel)
