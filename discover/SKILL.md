---
name: discover
description: Use when the user wants to scope a new serious project (business venture, outreach initiative, product build, system to set up, etc.) and asks to "plan X", "scope X", "let's figure out X", "aide-moi à monter X", "nouveau projet X", "je veux construire X", "je pense faire Y". Conducts an expert-driven interview — one question at a time — to produce a detailed execution-ready brief. Adapted from ryanismert/do-stuff-helper for Leo's single-user Claude Code setup (auto-memory as profile, life-os/projects as output dir, claude-mem:make-plan as downstream planner).
---

# Discover — Project Brief Interview

Conduct an iterative, expert-driven interview to produce a comprehensive brief. The brief must contain enough detail that a subsequent planning skill (`claude-mem:make-plan`) can build an execution plan without re-interviewing the user.

## Language and Tone

- **Interview in French** (the user's working language). All quoted prompts below are templates — render them in French when asking the user.
- Honor all feedback memories loaded via Claude Code auto-memory (`~/.claude/projects/-Users-leolabedan/memory/`). In particular:
  - No "go to bed" / no suggestions to postpone
  - Push for real numbers and sources — challenge vague claims
  - No flattery, no empty validation
  - Don't default to external orchestrators (n8n, Dify, Flowise) when Claude Code + skills + MCPs already cover the need
  - **Test live before claiming** — surface assumptions as open questions, not as facts
  - Never say "IA" to non-tech prospects (for Bebop Studio projects) — use "transition numérique", "automatisation", "mise en conformité"

## Checklist

Complete each step in strict order. Do not skip. Do not proceed to brief construction (Step 10) until the interview is complete and the user confirms (Step 8).

### Step 1: New vs. Existing Activity

Ask: *"Est-ce un nouveau projet à scoper, ou tu veux continuer un projet existant ?"*

- **Existing:** exit this skill, just help the user directly.
- **New:** proceed to Step 2.

### Step 2: Setup Project Directory

Propose a short slug (kebab-case, e.g. `crm-pompes-funebres`, `pipeline-linkedin-photo`). Confirm with the user, then create the directory via Bash:

```bash
mkdir -p ~/Documents/life-os/projects/<slug>
```

All project-specific files go here (brief, notes, assets).

### Step 3: Profile Context

The user's personal profile is ALREADY loaded in context via Claude Code auto-memory. Read all relevant memory files (`~/.claude/projects/-Users-leolabedan/memory/MEMORY.md` + linked `.md` files) to ground your expert context:

- `user_*.md` — who the user is (Leo Labedan, Bebop Studio, Toulouse, expert ComfyUI)
- `project_*.md` — current projects and direction (pompes funèbres, Kensei, etc.)
- `feedback_*.md` — how the user wants to work

Briefly acknowledge: *"J'ai ton profil chargé — je vais caler les questions sur ton contexte (Bebop Studio, pompes funèbres, tes contraintes, etc.)."*

### Step 4: Existing Materials

Ask: *"T'as déjà des trucs sur ce projet ? Notes, recherches précédentes, conversations, fichiers, liens — balance tout."*

If materials exist, read and incorporate them. Also search `claude-mem` for related past sessions:

```
mcp__plugin_claude-mem_mcp-search__search query="<slug or related keyword>"
```

If nothing relevant, acknowledge and continue.

### Step 5: Initial Description

Ask ONE open-ended question: *"Décris ce que tu veux faire et pourquoi. Aussi détaillé ou large que tu veux."*

Do not interrupt or steer — capture natural framing. Note themes, goals, constraints, motivations for use in later steps.

### Step 6: Expert Context Analysis (Internal)

Based on the user's description, determine internally:

1. **Domain(s):** What fields or disciplines does this span?
2. **Expert knowledge:** What would a domain expert know that a generalist wouldn't?
3. **Expert questions:** What would an expert ask to evaluate feasibility and design?
4. **Expert concerns:** What risks or pitfalls would an expert worry about?

**Do not present this analysis to the user.** Use it internally to guide Step 7.

### Step 6b: Software-Build Detection

If the user's description is primarily about building software (app, API, tool, platform), tell the user:

> *"Si le cœur du projet c'est du build techno, on gardera les specs produit pour plus tard (via `claude-mem:make-plan`). Ici on capte le BIG PICTURE — tout ce qu'il faut autour du code pour que le projet réussisse."*

Then in Step 7, ALSO cover:

- **Users & validation** — qui sont les vrais utilisateurs, comment tu testes avec du vrai monde
- **Deployment / infra** — ça tourne où, comment tu push les updates (mini PC elcrackito, cloud, local)
- **Launch & distribution** — comment les gens en entendent parler
- **Business model** (si applicable) — ça se finance comment
- **Post-launch** — et après v1 ? maintenance, support, itération

Keep the Description section at HIGH LEVEL (what the software does, enough to seed a PRD later). **Do NOT decompose architecture, features, or implementation here** — that's for `claude-mem:make-plan`.

**If NOT software** (outreach campaign, content plan, service offering, etc.): skip this step.

### Step 7: Iterative Expert Interview

Interview **one question at a time**. Each question must:

- Draw on Step 6's expert context
- Build on previous answers (never repeat covered ground)
- Target a specific section of the brief template (goal, scope, criteria, risks, etc.)
- Be concrete and specific — never generic

**Pacing rules:**

- ONE question per message
- Wait for the user's response before the next
- Adapt follow-ups based on what surfaces
- Invoke `omnisearch-research` (or `deep-research` for heavy topics) **at any point** when a claim would benefit from real investigation — never guess when you can search

**Coverage targets** (address ALL before Step 8):

- Goal and motivation
- Success criteria AND how to measure them
- Scope boundaries (what's IN, what's OUT)
- Key risks and mitigation ideas
- Timeline expectations or constraints
- Resource requirements (time, budget, skills, hardware)
- Dependencies on external factors (APIs, providers, people, deadlines)
- Background context a planner would need

**Anti-patterns:**

- ❌ Generic questions ("what are your goals?")
- ❌ Stacked questions in one message
- ❌ Accepting vague answers — always challenge: *"Concrètement, tu peux me donner un chiffre / un nom / une date ?"*
- ❌ Assuming a solution before understanding the problem
- ❌ Flattering ("good idea!") — just ask the next question

### Step 8: Coverage Check

When all Step 7 targets are covered, ask:

> *"On a couvert [liste des sujets]. Y'a d'autres angles que tu veux explorer avant que je draft le brief, ou c'est bon ?"*

- New topics raised → return to Step 7.
- User confirms done → proceed to Step 9.

**Hard gate:** cannot proceed to Step 10 until user explicitly confirms interview is complete.

### Step 9: Alignment with Broader Profile

Ask:

> *"Ce projet, il se branche comment avec tes autres objectifs (Bebop Studio, freelance ComfyUI, contenus, etc.) ? Ou il est à part ?"*

Then:

> *"Y'a un truc dans ta memory qui doit être mis à jour à cause de ce projet ?"*

If updates needed: note for Step 13 suggestion.
Keep this brief — natural checkpoint, not a second interview. If no profile-alignment discussion is relevant, skip to Step 10.

### Step 10: Construct the Brief

Draft the brief using this template. Fill every section with specific content from the interview. **No placeholder text.**

```markdown
# Brief: <Nom du projet>

## Goal (Objectif)
Ce que le projet vise à accomplir, clairement et concis.

## Why (Pourquoi)
La motivation — pourquoi ça compte pour l'utilisateur maintenant.

## Success Criteria (Critères de succès)
Indicateurs concrets et observables que le projet a réussi.

## Measurement (Mesure)
Comment chaque critère de succès sera mesuré ou évalué.

## Description
Quel est l'état final ? Quelles étapes intermédiaires imaginées. Si le projet inclut de construire un outil, qu'est-ce que c'est et qu'est-ce que ça fait au niveau high-level ?

## Scope

### In Scope
Ce qui est inclus dans ce projet.

### Out of Scope
Ce qui est explicitement exclu.

## Key Risks (Risques clés)
Risques identifiés avec idées de mitigation.

## Open Questions (Questions ouvertes)
Questions non résolues à traiter avant ou pendant l'exécution. Inclut tout claim non encore testé / vérifié.

## Background & Context
Connaissances de domaine, travail préalable, contraintes, tout contexte utile à un planificateur.

## Notes for Roadmap Planning
Timeline, contraintes de ressources, dépendances, suggestions de phasage — tout ce qui aide à bâtir un plan d'exécution phasé.
```

### Step 11: Self-Review

Before presenting the brief, check:

- [ ] Compréhensible par quelqu'un qui n'a pas suivi la conversation
- [ ] Critères de succès concrets et observables (chiffres, dates, états vérifiables)
- [ ] Risques reflètent une pensée d'expert — pas des risques génériques
- [ ] Scope clair (dedans/dehors)
- [ ] Notes roadmap ont assez de détail pour qu'un planner phased construise un plan
- [ ] Pas de placeholder ou langage vague
- [ ] Questions ouvertes genuines (pas déjà répondues dans l'interview)
- [ ] **Tout claim non testé est listé dans Open Questions** (pas présenté comme fact)

### Step 12: Final Questions

If self-review found gaps, ask 1–3 targeted questions to fill them. Otherwise skip.

### Step 13: Save Brief

1. **Write** the brief to `~/Documents/life-os/projects/<slug>/brief.md`.
2. **Tell the user the path** so they can open it.
3. **If Step 9 flagged profile updates** — ask: *"Tu veux qu'on ajoute une entrée dans ta memory (`project_<slug>.md`) ?"*
   - If yes: create `~/.claude/projects/-Users-leolabedan/memory/project_<slug>.md` with frontmatter (`type: project`) and append a one-line entry to `~/.claude/projects/-Users-leolabedan/memory/MEMORY.md`.
   - If no: skip.
4. **Suggest the next step:**
   > *"Brief sauvé. Prochaine étape logique : plan d'exécution phasé via `claude-mem:make-plan`. Tu veux qu'on enchaîne ?"*
   - Yes → invoke `claude-mem:make-plan` with the brief path as input.
   - No → acknowledge and stop.

## Cross-Skill Invocations

- **`omnisearch-research`** — during Step 7 for any claim-verification, competitor check, market sizing, pricing reality-check
- **`deep-research`** — for heavier multi-source investigation (state of the art, comparative analysis)
- **`mcp__plugin_claude-mem_mcp-search__search`** — in Step 4 to find related past sessions
- **`claude-mem:make-plan`** — suggest in Step 13 after brief is saved (produces the phased execution plan)

## Don't

- Don't skip or reorder steps
- Don't ask multiple questions at once
- Don't accept vague answers — challenge for specifics
- Don't default to "the best stack is X" without hearing constraints first
- Don't write code or technical specs here — that's for `claude-mem:make-plan`
- Don't flatter or validate without basis
- Don't claim something works without having tested it live — flag it in Open Questions instead
