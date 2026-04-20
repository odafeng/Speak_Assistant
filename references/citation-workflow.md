# Citation Workflow

## Principle

Every factual claim that the audience could reasonably ask "where's that from?"
should be backed by a citation. This skill uses a **two-tool citation pipeline**:

- **OpenEvidence MCP** — discovery and claim synthesis (LLM-on-literature)
- **PubMed MCP** — authoritative metadata and BibTeX source

OpenEvidence never appears in `references.bib`. It's a discovery engine; PubMed
is the citation record.

## Pipeline

```
Clinical claim to support
        ↓
   OpenEvidence MCP (oe_ask)          ← discovery & synthesis
        ↓
   Extract PMIDs from OE response
        ↓
   PubMed MCP (get_article_metadata)  ← authoritative metadata
        ↓
   Format as BibTeX → references.bib
        ↓
   Cite inline with @citekey in talk.qmd
        ↓
   Quarto renders → numbered superscripts + references slide
```

For well-known papers, landmark trials, or your own prior work, skip OpenEvidence
and go straight to PubMed — don't burn OE quota on direct lookups.

## Using PubMed MCP

PubMed MCP serves two roles in this pipeline:

**Role A — Direct search** (when you already know what you're looking for):

1. Call `PubMed:search_articles` with specific keywords (not the full claim)
2. Skim the top 3–5 hits; pick the most relevant
3. Get full metadata via `PubMed:get_article_metadata` using the PMID
4. Convert to BibTeX (Claude can format directly from the metadata)
5. Append to `<talk_folder>/references.bib`

**Role B — Metadata lookup after OpenEvidence** (the main pipeline):

1. OpenEvidence returned a PMID in its response
2. Call `PubMed:get_article_metadata` with that PMID
3. Convert to BibTeX (skip the search step — you already know the paper)
4. Append to `<talk_folder>/references.bib`

Role B is much faster because you skip the ranked-hits triage step.

### BibTeX format (Vancouver-compatible)

```bibtex
@article{huang2025sdi,
  author = {Huang, Shih-Feng and Chen, Yu-Hsun and Wu, Chih-Chien},
  title = {Surgical difficulty index for laparoscopic TME},
  journal = {International Journal of Colorectal Disease},
  year = {2025},
  volume = {40},
  number = {3},
  pages = {245--253},
  doi = {10.1007/s00384-025-12345-6}
}
```

### Citekey convention

Format: `<firstauthor><year><shortkeyword>`

- `@huang2025sdi` — first author Huang, year 2025, topic SDI
- `@smith2023tme` — first author Smith, year 2023, topic TME
- For same-author same-year: append letter — `@huang2025a`, `@huang2025b`

Keep citekeys under 20 chars and avoid non-ASCII characters.

## OpenEvidence MCP — recommended discovery tool

OpenEvidence is an LLM-powered clinical evidence assistant built on peer-reviewed
literature. It's faster than hand-searching PubMed for synthesizing a claim
across many papers, and it returns inline citations with PMIDs that you can
then pull through PubMed MCP for clean BibTeX.

### Install (one-time, local)

There is no hosted/official OpenEvidence MCP — you install an unofficial
open-source server locally that uses your own OpenEvidence browser session for
auth.

```bash
# Clone the server
git clone https://github.com/bakhtiersizhaev/openevidence-mcp
cd openevidence-mcp

# Install (macOS / Ubuntu scripts provided)
./scripts/setup-macos.sh           # or setup-ubuntu.sh on Linux

# One-time login (opens browser, sign in to your OpenEvidence account)
npm run login

# Smoke test
npm run smoke
```

Requires Node.js 20+, npm 10+, and an OpenEvidence account. Session state is
saved locally; re-run `npm run login` when the session expires.

### Register with Claude Desktop / Claude Code

Add to your MCP servers config:

```json
{
  "mcpServers": {
    "openevidence": {
      "command": "node",
      "args": ["/ABSOLUTE/PATH/openevidence-mcp/dist/server.js"]
    }
  }
}
```

Restart Claude. The server will appear as `openevidence` in connected MCPs.

### Tools exposed

| Tool | Purpose |
|---|---|
| `oe_auth_status` | Check that the browser session is still valid |
| `oe_ask` | Ask a clinical question; returns a synthesized answer with inline citations |
| `oe_history_list` | List your previous OpenEvidence questions |
| `oe_article_get` | Retrieve the full payload of a specific article by ID |

In a Claude session these appear as `openevidence:oe_ask` etc. (or with the
server UUID prefix, depending on client).

### Recommended pipeline: OE for discovery, PubMed for citation

For every claim that needs a source:

1. **Formulate the claim as a clinical question**
   - Good: "What is the reported anastomotic leak rate after robotic total
     mesorectal excision?"
   - Bad: "anastomotic leak" (too broad — treat like a PubMed search instead)

2. **Call `oe_ask`** with the question. Wait for completion.

3. **Parse the response.** OE returns:
   - A synthesized prose answer
   - Inline citations, each linked to a specific paper (PMID or DOI usually
     available in the response metadata)
   - Key numbers with attribution

4. **Extract PMIDs** for the 2–4 citations that actually support the claim.

5. **Drill down to PubMed for each PMID**:
   - Call `PubMed:get_article_metadata` with the PMID
   - Format as BibTeX
   - Append to `references.bib`

6. **Use `@citekey` in talk.qmd**.

**Why this two-step dance:**

- OE is an LLM-on-top-of-literature. Its answer is a *synthesis*, and like any
  LLM output, individual claims within the synthesis need primary-source
  verification before you stand up and say them in front of a room.
- PubMed metadata is the authoritative record — what actually gets cited,
  what appears in the references slide, what survives copyediting.
- OE never appears in `references.bib`. It's a discovery tool, not a citation.

### Academic integrity checkpoint

When OE says "Paper X reports a leak rate of 8.2%", **always** verify the
paper actually reports that number. OE is accurate most of the time, but
hallucinations in medical LLMs are a known failure mode — and the audience in
Q&A will fact-check citations that sound suspicious. If in doubt, read the
abstract yourself (via `PubMed:get_article_metadata` which returns the abstract
text) before committing the citation.

### When NOT to use OpenEvidence

- **Methodology details** of a specific paper (e.g., "what regression did
  Smith 2023 use?"). Go straight to the paper.
- **Your own prior work.** You know it better than any LLM synthesis.
- **Landmark trials with names you already know** (e.g., COLOR II, ROLARR).
  Just PubMed the trial name directly.
- **Anything where the claim already has an established, uncontested citation
  in your field.** OE's value is synthesizing across many sources; don't burn
  OE quota for a one-to-one lookup.

## Citing in talk.qmd

Single citation:
```markdown
Laparoscopic TME has non-inferior oncological outcomes [@smith2023tme].
```

Multiple citations:
```markdown
Recent meta-analyses support this conclusion [@smith2023tme; @chen2024meta; @johnson2024].
```

Suppress author name (for narrative citations):
```markdown
As @huang2025sdi demonstrated, the SDI correlates with operative time.
```

## Render output

Quarto renders:

- Inline: superscripted number (Vancouver CSL) or "(Smith et al., 2023)" (APA CSL)
- References slide: auto-generated from the `{#refs}` div at the end of talk.qmd

Switch CSL style by changing one line in the YAML frontmatter:

```yaml
csl: https://www.zotero.org/styles/vancouver           # Medical journals
csl: https://www.zotero.org/styles/apa                 # Psychology, social sciences
csl: https://www.zotero.org/styles/nature              # Nature journals
csl: https://www.zotero.org/styles/ieee                # Engineering
```

## What NOT to do

- **Do not** paste raw citation strings into the slide body ("Smith et al., NEJM 2023")
- **Do not** hand-number citations — let Quarto/CSL handle numbering
- **Do not** cite papers you haven't actually read the abstract of — the audience
  will catch mistakes during Q&A and it will be embarrassing
- **Do not** cite more than 3 sources in one sentence — pick the best

## Self-citations

When citing Fredric's own prior work, the citekey prefix is typically `huang`
or `huang<year>`. Examples from his bibliography:

```bibtex
@article{huang2025racusum,
  author = {Huang, Shih-Feng and others},
  title = {RA-CUSUM learning curves for robotic colorectal surgery},
  journal = {Journal of Robotic Surgery},
  year = {2025}
}

@article{huang2025rissa,
  author = {Huang, Shih-Feng and others},
  title = {Video-annotated RiSSA proficiency assessment},
  journal = {International Journal of Colorectal Disease},
  year = {2025}
}
```

Check the `sources/` folder for prior papers he has included — these are
almost always meant to be self-cited in the relevant talk.
