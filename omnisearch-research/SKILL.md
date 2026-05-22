---
name: omnisearch-research
description: Method and discipline for conducting high-quality web research via the `omnisearch-plus` MCP (Tavily → Brave → Linkup → SearXNG cascade + GitHub) and cross-referencing with the local SearXNG instance for specialized sources (Reddit, HackerNews, arxiv, StackOverflow, GitHub issues, npm/pypi). Use this skill whenever you need to search the web, look up information, research any topic, find documentation or articles, verify a fact, investigate an open-source project or library, compare options, read a webpage, cross-reference sources, or invoke any `mcp__omnisearch-plus__*` or `mcp__searxng__*` tool. Also use when the user asks you to research, investigate, find, look up, compare, gather info, dig into, or do a deep-dive — even if they don't explicitly mention omnisearch-plus, searxng, or "search". Covers tool selection, provider selection, query patterns, anti-bias triangulation, and a concrete end-to-end workflow.
---

# omnisearch-research — how to actually do web research in this setup

This environment has a curated search stack: the `omnisearch-plus` MCP (Tavily, Brave, Linkup, SearXNG cascade + GitHub) for breadth and AI-grounded results, and the local SearXNG instance at `127.0.0.1:8888` for specialized sources (Reddit, HackerNews, arxiv, StackOverflow, GitHub issues, Wikipedia, MDN, npm, pypi, crates.io, pkg.go.dev, Microsoft Learn, Docker Hub). Use them **together**. A lone GitHub search is not research.

**Key difference vs the old `omnisearch`:** `omnisearch-plus` runs a **sequential cascade** on `provider: "auto"` — if Tavily hits its free-tier cap or returns empty, it falls through to Brave, then Linkup, then SearXNG. Quota usage is tracked in `~/.config/omnisearch-plus/quota.json` and resets on the 1st of each month. You can still force a specific provider explicitly. Snippets are auto-cleaned (nav/signup/image-placeholder stripping) and truncated to ~500 chars; `web_extract` remains the source of truth for full content. GitHub queries without qualifiers get `in:file` (code) or `in:name,description` (repos) auto-appended so they don't return empty.

## The core discipline

Good research here is not "run one search, read the results, done." It's a short loop:

1. **Pick the right tool for the shape of the question.** Different tools surface different things — factual blurbs, synthesized answers, code, or primary sources.
2. **Use ≥2 independent providers for any substantive claim.** One provider = one blind spot. Tavily and Brave are both broad-web but have surprisingly different indices — the union is your triangulation seed.
3. **Extract full content from the top 2–5 sources.** Snippets are 150 chars and lie. Until you've read the page, the finding isn't yours to report.
4. **Cross-reference with SearXNG for primary and lived-experience sources.** Omnisearch gives you polished blog posts and docs; SearXNG gives you Reddit threads, GitHub issues, arxiv papers, StackOverflow answers — the stuff that reveals what actually happens in practice.
5. **If sources disagree, surface the disagreement** instead of picking the loudest voice. Confidence-tag the findings.

The north star is research that is **precise, useful, and not skewed** — not "fast."

---

## Tool selection — which `mcp__omnisearch-plus__*` for what

The omnisearch-plus MCP exposes four tools. Pick by the *shape* of what you need back, not by habit.

### `mcp__omnisearch-plus__web_search` — your workhorse

Use when you want a **list of relevant pages to then read**. Default for almost any topic.

- `provider: "auto"` (default) — cascades Tavily → Brave → Linkup → SearXNG. Good for "just give me results, I don't care which provider." The free-tier that still has budget wins.
- `provider: "tavily"` — best for **factual queries**. Results are pre-filtered for relevance and credibility. Start here for "what is X / how does X work / best practices for X / state of the art of X."
- `provider: "brave"` — best for **freshness** and **query operators**. Brave supports `site:`, `filetype:`, `before:`, `after:`, `lang:`. Reach for it when you need time-sensitive info or to constrain to a specific domain.
- `provider: "linkup"` — rare for `web_search`; mostly used via `ai_search`. Use here only if Tavily+Brave both miss.
- `provider: "searxng"` — SearXNG in plain search mode. Fallback when the paid APIs are exhausted.
- `include_domains` / `exclude_domains` — narrow to known-good sources or strip out noise (e.g. exclude `medium.com` for low-quality SEO farms).
- `limit` defaults to 10; bump to 20 only if the topic is deliberately broad.

**Run both `tavily` and `brave` in parallel** for any non-trivial topic — they overlap roughly half, so the union is already a form of triangulation. Don't rely on `auto` alone for substantive research: `auto` picks ONE provider, which is ≠ triangulation.

### `mcp__omnisearch-plus__ai_search` — synthesized answers

Use when you want a **pre-synthesized answer with citations**, not a list of links. Good for orientation at the start of a deep dive, or for factual lookups where "the answer + its 3 supporting sources" is enough.

- `provider: "linkup"` is the primary provider. Linkup does deep agentic search — it runs multiple internal queries, reads sources, and returns a grounded answer with URLs. Latency is ~5–15 seconds.
- `provider: "searxng"` is the fallback when Linkup is exhausted. It aggregates SearXNG results into a synthesized summary — shallower than Linkup but offline-ish.
- `provider: "auto"` cascades Linkup → SearXNG.

**Never use `ai_search` alone as your only research step.** The synthesis can be confident-sounding nonsense when the underlying sources are thin. Always follow up with `web_search` + `web_extract` on the cited URLs to verify, especially before reporting a finding as fact.

### `mcp__omnisearch-plus__github_search` — code and repos **only**

Use **only when the question is specifically about code, libraries, or repositories**. Not for topic research.

- `search_type: "code"` — find specific code patterns. Supports `filename:`, `path:`, `repo:`, `user:`, `language:`, `in:file`. Example: `"asyncio.gather" language:python in:file`. If you omit qualifiers, `omnisearch-plus` auto-appends `in:file` so the query doesn't 422.
- `search_type: "repositories"` — find projects. Sort by `stars` (popularity), `updated` (liveness), or `forks` (adoption). Example query: `"vector database" language:rust`. Short queries (≤3 words) without qualifiers get `in:name,description` auto-appended.
- `search_type: "users"` — find developers or orgs.

The `reformulated_query` field in the response tells you if auto-qualifiers were added. If it's present, the raw query you typed would have returned 0 results without the MCP's help.

**The single biggest mistake you can make is to default to `github_search` for topic research.** It only sees GitHub — no blogs, no docs, no papers, no forums, no announcements. Using it as a primary tool for a non-code question will give you a GitHub-only view of the world and you will miss 90% of what matters. (Concrete failure mode: answering "what are the best Claude Code skills for deep research?" with only `github_search` — the result is 4 repos and zero awareness of Anthropic's cookbook, community blogs, engineering posts, or discussion forums. Don't do that.)

### `mcp__omnisearch-plus__web_extract` — read a specific URL

Use to **actually read the content** of pages you already have URLs for.

- `provider: "tavily"` is the primary and currently only configured provider (SearXNG fallback planned but not wired).
- `extract_depth: "basic"` (default) → clean text of the main content.
- `extract_depth: "advanced"` → also pulls tables, structured data, deeper page elements. Use for docs pages, release notes, or anything where layout carries meaning.
- `url` accepts a **string or an array**. Always pass the array form when you have ≥2 URLs — one call with N URLs is much faster and cheaper than N calls.

**You should almost always call `web_extract` on the top 2–5 results of a `web_search`.** Snippets are cleaned but capped at ~500 chars — the full page is the actual evidence. If you report a finding without having read the source page, you are guessing. **Alternative**: if you already have the exact URL (docs page, GitHub README, blog post you have the link to), native `WebFetch` is also fine and often simpler. Don't force `web_extract` when `WebFetch` is cleaner.

---

## Provider quick-ref — what actually works

Only these five providers are wired into `omnisearch-plus`. Do not call others.

| Provider | Via tool | Strengths | Weaknesses | Free tier |
|---|---|---|---|---|
| **Tavily** | `web_search`, `web_extract` | AI-optimized, grounded, factual, good extraction, clean output | US-centric, sometimes stale for very recent news | 1000/mo |
| **Brave** | `web_search` | Fresh, independent index, query operators (`site:`, `filetype:`, `before:`, `after:`, `lang:`) | No AI grounding, noisier results | 2000/mo |
| **Linkup** | `ai_search`, `web_search` (rare) | Deep agentic search, European coverage, cited answers | Slower (~5–15s), opaque reasoning | 1000/mo |
| **SearXNG** | `web_search`, `ai_search` | Unlimited, local, last-resort fallback | Upstream engines often rate-limit / CAPTCHA | unlimited |
| **GitHub** | `github_search` | Authoritative for code/repos/users, auto-qualifier reformulation | GitHub-only — useless for non-code research | 5000/hr authenticated |

**Exa, Kagi, Firecrawl, and Perplexity** are **not wired** in `omnisearch-plus`. Don't pass them as a provider — they will reject at the schema level.

When `auto` can't find a working provider (all exhausted), the tool returns an error with `tried_providers: [...]`. Check the quota file at `~/.config/omnisearch-plus/quota.json` if you see this — a provider marked `"exhausted": true` will stay skipped until the monthly reset.

---

## Cross-referencing with SearXNG — the anti-bias move

The local SearXNG instance at `http://127.0.0.1:8888` is the killer complement to `omnisearch-plus`. It's wired with ~20 specialized engines that `omnisearch-plus` doesn't cover well: **Reddit, HackerNews, StackOverflow, GitHub (via its API), MDN, arxiv, Semantic Scholar, Wikipedia, npm, pypi, crates.io, pkg.go.dev, Microsoft Learn, Docker Hub**, plus `brave.*` for general web. These are primary and lived-experience sources. They are where you find what actually happens in practice — not the marketing version.

Note: `omnisearch-plus` already uses SearXNG internally as its last-resort fallback on `provider: "auto"`. When you want SearXNG's **specialized engines** (Reddit bangs, arxiv bangs, etc.), go through the direct `mcp__searxng__*` tool or `curl` — not through `omnisearch-plus web_search provider:"searxng"`, which just does a plain aggregated query.

### How to query SearXNG

Two equivalent paths:

**Option A — the MCP tool** (preferred when you want structured results in-context):
```
mcp__searxng__search with query="..."
```

**Option B — curl directly** (fast, transparent, scriptable):
```bash
curl -s "http://127.0.0.1:8888/search?q=YOUR+QUERY&format=json" | jq '.results[] | {title, url, engine}'
```

### Bang shortcuts to target a single engine

Prefix the query with a bang to hit one engine only:

- `!re query` → Reddit (real opinions, complaints, experience reports)
- `!ho query` → HackerNews (technical discussion, news threads)
- `!gh query` → GitHub (issues, discussions, READMEs)
- `!so query` → StackOverflow (not officially documented but worth trying; otherwise use `&categories=it`)
- `!arxiv query` → arxiv papers
- `!wp query` → Wikipedia
- `&categories=it` → whole IT stack in one shot (stackoverflow + mdn + docker hub + microsoft learn + package registries)

### When to bring SearXNG in

- **Any "is X actually good"** → Reddit + HackerNews. Omnisearch gives you vendor pages; SearXNG gives you people complaining.
- **Any academic / research claim** → arxiv + Semantic Scholar. Omnisearch rarely surfaces papers.
- **Any "how do I do X in language Y"** → StackOverflow + MDN + language docs via `categories=it`.
- **Any open-source tool evaluation** → GitHub issues and discussions via `!gh` — this is where you find the real limitations and workarounds that marketing pages hide.
- **Any fresh bug / regression** → Reddit + HackerNews + GitHub issues.

### The triangulation rule

For any claim you plan to report as fact, verify it appears in **≥2 sources from ≥2 different provider types**. Example process for a claim like "LangChain's `RunnableSequence` was deprecated in v0.3":

1. `web_search` (tavily + brave in parallel) → blog posts / docs confirm.
2. SearXNG `!gh langchain runnable sequence deprecated` → GitHub issues / changelog confirm.
3. `web_extract` on the official changelog URL → primary source confirms.

If step 2 disagrees with step 1, that's a red flag — **report the disagreement** rather than papering over it. Often the GitHub-sourced truth is more current than the blog-sourced truth.

---

## Query patterns that actually work

### Parallelize independent queries

When you need to check several angles of a topic, fire **all searches in a single tool-call message**. They run concurrently. Sequential calls waste 4–6× the wall-clock time. Example for "evaluate Framework X":

```
Single message, five tool calls:
  1. mcp__omnisearch-plus__web_search      tavily  "Framework X best practices 2026"
  2. mcp__omnisearch-plus__web_search      brave   "Framework X site:news.ycombinator.com"
  3. mcp__omnisearch-plus__github_search   repos   "Framework X" sort:stars
  4. Bash   curl searxng !re          "Framework X production experience"
  5. Bash   curl searxng !arxiv       "Framework X"
```

Five provider types, one round trip. That's real triangulation.

### Use operators, don't wish

Brave and SearXNG both support Google-style operators. Use them aggressively:

- `site:docs.python.org asyncio gather` — official docs only
- `filetype:pdf "retrieval augmented generation"` — papers and reports
- `before:2024 after:2023 "model context protocol"` — time-boxed
- `-site:medium.com -site:towardsdatascience.com` — strip low-quality blog farms
- `"exact phrase"` — force phrase match

### The search loop

A single search gives you *vocabulary*, not answers. The loop:

1. First search (broad) → read the top 2–3 results via `web_extract`.
2. Note the jargon the domain actually uses — the real terms, not your initial guess.
3. Second search using that jargon → much better results.
4. Extract again, synthesize.

Skipping the loop is the single biggest quality drop in research.

### Follow up with specificity

If `ai_search` linkup gives you a partial or vague answer, feed the gap back as a more specific follow-up: "Given X, how does Y handle Z in the context of W?" Linkup rewards specificity.

---

## Anti-patterns — do not do these

- ❌ **One-shot research.** "I ran one search, read the snippets, I'm done." That's a starting point, not a deliverable. Minimum for substantive research: ≥2 `omnisearch-plus` providers (Tavily + Brave explicit, **not** `auto` alone) + SearXNG cross-ref + `web_extract` on the top 3 URLs.
- ❌ **Defaulting to `github_search` for topic research.** GitHub is a walled garden. If the question isn't "find me code / a repo / a developer," start with `web_search` + `ai_search`. Reach for `github_search` only for explicitly code-shaped questions.
- ❌ **Single-source claims.** If only one source says X, X is a rumor, not a fact. Either find a second source or label it `unverified` in the output.
- ❌ **Trusting snippets.** Search-result snippets are ~150 chars and often out of context. Always `web_extract` before citing.
- ❌ **Ignoring SearXNG's specialized engines.** The polished web results are fine but miss the messy truth. If you don't cross-reference with Reddit / HackerNews / arxiv / GitHub issues for any substantive topic, you are getting the PR version of reality.
- ❌ **Sub-agent research without briefing.** When delegating research to a sub-agent, explicitly tell it which omnisearch tools to use, which SearXNG engines to hit, and to avoid native `WebSearch`/`WebFetch`. Sub-agents do **not** auto-inherit this skill's guidance — you must transmit it in the prompt.
- ❌ **Calling unavailable providers.** `kagi`, `exa`, `firecrawl`, `perplexity` are **not wired** in `omnisearch-plus`. Stick to `tavily`, `brave`, `linkup`, `searxng`, `github`, or `auto`.
- ❌ **Sequential searches.** Independent queries in one tool-call message run concurrently. Doing them one after the other wastes time and context.
- ❌ **Skipping the search loop.** The first search gives vocabulary, not answers. If you synthesize after one round, you are synthesizing over noise.

---

## End-to-end workflow

Use this template whenever the user asks for research on a topic they want to act on:

### 1. Orient (10 seconds of thinking, no tool calls)
What's the shape of the question? Factual lookup / opinion / technical depth / code / comparison? That determines which tools to reach for.

### 2. Broad sweep (parallel, one tool-call message)
- `web_search` tavily — factual base
- `web_search` brave (with `site:` operators if you know good sources) — fresh and operator-driven
- `ai_search` linkup — synthesized overview
- SearXNG `!re` — lived experience
- SearXNG `!arxiv` or `!ho` if academic or technical

### 3. Extract (parallel, one tool-call message)
`web_extract` with an array of the top 3–5 URLs from the sweep. One call, not N.

### 4. Identify disagreements and gaps
What do sources disagree on? What's missing? Where is the evidence thin?

### 5. Targeted follow-up (parallel)
Specific queries to resolve disagreements and fill gaps. Use operators this round — you now know the vocabulary of the domain.

### 6. Synthesize with confidence tags
Report findings tagged:

- **confirmed** — ≥2 independent sources from ≥2 provider types agree
- **likely** — 1 strong primary source (official doc, paper, changelog)
- **disputed** — sources disagree; surface the disagreement explicitly
- **unverified** — only 1 weak source; flag it as such and don't lean on it

Inline the source URLs. Be honest about what you couldn't verify.

### Quick-lookup shortcut

For single factual questions ("what's the latest stable version of X", "what port does Y default to"), one `web_search` tavily + `web_extract` on the top result is enough. Match effort to stakes.

---

## Self-check before reporting research done

Before telling the user "here's what I found," answer these five questions honestly:

1. Did I use **≥2 `omnisearch-plus` providers explicitly** (e.g. Tavily + Brave), or did I only use `auto` (which picks one)?
2. Did I cross-reference with **SearXNG** for at least one specialized angle (Reddit / HN / arxiv / GitHub issues)?
3. Did I `web_extract` the **full content** of my top sources, or did I only read snippets?
4. For every factual claim in my report, can I point at **≥2 independent sources**?
5. Am I **reporting any disagreements** between sources, or did I paper them over?

If any answer is "no," go back to the loop. This skill exists so research is done *right*, not *fast* — when speed matters more than correctness, that's a quick-lookup, not research.
