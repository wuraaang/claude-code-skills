---
name: dev-browser-safe
description: Garde-fous OBLIGATOIRES pour toute action browser via dev-browser (X, LinkedIn, e-commerce, etc.). Charge ce skill AVANT toute action automatisée pour appliquer rate limits, délais minimaux, heures permises, et exiger confirmation pour actions sociales. Utilise systématiquement quand l'utilisateur demande "va sur", "scrape", "extrait", "logge-toi", "clique", "remplis", "poste sur X", "like", "follow", "screenshot", ou tout pilotage browser. Sans ce skill, risque ban du compte. CHARGER EN PARALLÈLE de dev-browser:dev-browser, jamais à la place.
---

# dev-browser-safe — Garde-fous obligatoires

Ce skill encadre TOUTE utilisation de `dev-browser:dev-browser` pour éviter le ban des comptes (X, LinkedIn, etc.). Les règles ci-dessous sont **non-négociables** sans dérogation explicite et assumée par l'utilisateur.

## 1. Profils de risque

À choisir au début de chaque session (ou par défaut = `perso`, le plus strict). Demander à Leo s'il y a doute.

| Profil | Quand l'utiliser | Niveau seuils |
|---|---|---|
| `burner` | Compte test/jetable, ban = pas grave (ex: nouveau compte X dédié à la veille) | Permissifs |
| `perso` | Compte business Bebop, ban = catastrophe | **Stricts (par défaut)** |
| `client` | Compte d'un client (futur) | Ultra-conservateurs |

## 2. Hard caps quotidiens (validés par recherche 2024-2026)

Sources : Elon Musk officiel juillet 2023 (limites lecture), X Help (100 tweets/h), community r/automation + twesocial.

| Action | Profil burner | Profil perso | Profil client |
|---|---|---|---|
| Lecture tweets/posts | 500/jour | **400/jour** | 200/jour |
| Posts (tweets) | 10/jour ⚠️ | **5/jour** ⚠️ | 2/jour ⚠️ |
| Likes | 50/jour ⚠️ | **20/jour** ⚠️ | 10/jour ⚠️ |
| Follows | 15/jour ⚠️ | **5/jour** ⚠️ | 2/jour ⚠️ |
| DMs automatisés | 0 (jamais) | 0 (jamais) | 0 (jamais) |

⚠️ = exige confirmation explicite Leo avant chaque action.

## 3. Délais minimaux entre actions same-type

| Action | Délai min |
|---|---|
| Lecture/scroll | 3-15 sec randomisé gaussien (pas linéaire) |
| Likes | 30 sec |
| Posts | 5 min |
| Follows | 2 min |
| Recherche/navigation page | 5 sec |

## 4. Règles ABSOLUES (non-négociables)

### ❌ INTERDITS
- **Mode headless** sur tout site avec anti-bot (X, LinkedIn, Insta, FB) — flag automatique. Toujours fenêtre Chrome visible.
- **Action entre 1h et 7h** heure Paris — pattern bot évident, l'humain dort.
- **Action sociale (post/like/follow/DM) sans confirmation explicite Leo** — pas d'autonomie sociale, jamais.
- **Burst** (>3 actions same-type en moins de 30 sec) — flag immédiat.
- **Sessions >45 min** continues — pause forcée.

### ✅ OBLIGATOIRES
- Chrome perso visible (window non-headless)
- Logger CHAQUE action dans `state/daily-counter.jsonl`
- Vérifier le compteur AVANT chaque action
- Délais randomisés gaussiens (pas linéaires)
- Pause de 1h+ entre 2 sessions

## 5. Mécanisme de respect (le cœur du design)

C'est ce qui garantit que les règles sont SUIVIES, pas juste écrites. **4 mécanismes complémentaires** :

### (a) Trigger automatique
La description "pushy" du frontmatter ci-dessus matche tous les triggers browser. Donc ce skill est chargé en parallèle de `dev-browser:dev-browser` à chaque demande Leo. Pas d'oubli possible.

### (b) Compteur persistant (fichier, pas mémoire)

Avant chaque action, **exécuter ces 2 vérifications Bash** :

```bash
# 1. Compter les actions du jour pour ce type
TODAY=$(date +%Y-%m-%d)
COUNT=$(grep "^${TODAY}" ~/.claude/skills/dev-browser-safe/state/daily-counter.jsonl 2>/dev/null \
  | grep "| <ACTION_TYPE>" | wc -l | tr -d ' ')

# 2. Comparer au hard cap du profil → si >= cap, REFUSE
```

Après chaque action exécutée :

```bash
echo "$(date -Iseconds) | <profile> | <action_type> | <target>" \
  >> ~/.claude/skills/dev-browser-safe/state/daily-counter.jsonl
```

Format du log JSONL : `2026-04-26T14:23:11+02:00 | perso | like | https://x.com/AnthropicAI/status/123`

Le fichier survit aux changements de session, donc l'état est préservé entre toutes nos conversations.

### (c) Pré-action checklist obligatoire (5 vérifs)

Avant CHAQUE action browser, passer ces 5 vérifs mentalement :

1. ☑ **Mode non-headless** — Chrome window visible ?
2. ☑ **Heure permise** — `date +%H` entre 7 et 24 (pas entre 1h et 7h) ?
3. ☑ **Compteur sous limite** — count(action_type aujourd'hui) < hard_cap[profil] ?
4. ☑ **Délai respecté** — temps depuis dernière action de même type ≥ délai min ?
5. ☑ **Action sociale** → Leo a confirmé explicitement avec "OK <action>" ?

**Si UNE vérif échoue → REFUSER l'action** et expliquer pourquoi à Leo.

### (d) Confirmation explicite pour actions sociales

Pour POST, LIKE, FOLLOW, DM — JAMAIS d'exécution sans validation explicite Leo. Format obligatoire :

```
Je vais [ACTION] [CIBLE].
Détails : [contenu du tweet | profil à follow | etc.]
Profil : [perso | burner]
Compteur aujourd'hui : X/CAP

Confirme avec "OK [action]" pour exécuter.
```

Si Leo répond OK → exécuter + log.
Si Leo silencieux ou modifie → attendre/ajuster.
Si Leo dit non → annuler, pas de log.

## 6. Workflow standard "Leo demande une action de lecture"

1. Leo : *"va sur x.com et cherche tweets sur claude code"*
2. Charger `dev-browser:dev-browser` + ce skill (auto via triggers)
3. Pré-action checklist :
   - Mode non-headless ? ☑
   - Heure 14h ? ☑
   - Profil = `perso` (par défaut) — demander à Leo si burner souhaité (silence = perso)
   - Compteur lecture aujourd'hui < 400 ? ☑
   - Délai = N/A (1ère action)
4. Exécuter l'action avec délais randomisés gaussiens (3-15s entre scrolls)
5. Log : `echo "$(date -Iseconds) | perso | read | x.com/search" >> daily-counter.jsonl`
6. Retourner résultat à Leo

## 7. Workflow "action sociale"

1. Leo : *"like le tweet de @AnthropicAI sur Claude 5"*
2. Charger skills, faire checklist
3. Trouver le tweet (= lecture, déjà loggée)
4. **Stop avant le like.** Afficher :
   ```
   Je vais LIKE le tweet de @AnthropicAI :
   "Claude 5 announcement..."
   Profil : perso
   Compteur likes aujourd'hui : 0/20

   Confirme avec "OK like" pour exécuter.
   ```
5. Si Leo "OK like" → exécuter + log
6. Sinon → attendre

## 8. Profil par défaut + override

- **Par défaut** : `perso` (le plus strict, safe par construction)
- Leo peut basculer en début de session : *"utilise le profil burner pour cette session"*
- Le profil sélectionné est **noté dans chaque ligne du log** (3ème colonne) — donc audit facile

## 9. Que faire si Leo demande de violer les règles

Exemple : *"like 100 tweets en 1 min"* ou *"poste 20 tweets d'affilée"*.

**Refuser fermement** avec ce template :
```
Je ne peux pas faire ça — risque de ban [temporaire/permanent] de ton compte X.
Source : [chiffre community/officiel].
Si tu insistes en assumant le risque, dis explicitement :
"j'assume le risque de ban, fais quand même".
Sans cette phrase exacte, je n'exécute pas.
```

Si Leo prononce la phrase exacte → exécuter MAIS logger avec un flag `OVERRIDE` dans le compteur pour traçabilité.

## 10. Référence rapide — sources des seuils

- **Lecture 600/jour (unverified)** : Elon Musk tweet 1er juillet 2023, USA Today
- **Posts 100/heure** : X Help (rules and policies)
- **Headless detection** : Jonathan Soma (jonathansoma.com)
- **Behavioral fingerprinting** : multilogin.com janvier 2026, r/automation
- **Likes/follows community estimates** : twesocial avril 2025

## 11. Création initiale du dossier `state/`

À la 1ère utilisation, si `~/.claude/skills/dev-browser-safe/state/` n'existe pas :
```bash
mkdir -p ~/.claude/skills/dev-browser-safe/state
touch ~/.claude/skills/dev-browser-safe/state/daily-counter.jsonl
```

Puis logger normalement.
