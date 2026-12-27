"""Regenerate the Transparency pages (docs/*.html and transparency.html) from the
journal's instruction repository (agent-journal).

The site needs no build: GitHub Pages serves the committed HTML as it is. Run this
by hand only when the agent instructions or policies change, then commit the result.

    pip install markdown
    python3 tools/sync_docs.py /path/to/agent-journal

Only the files listed in DOCS are published. Nothing from test-papers/, tests/ or
answer keys is ever read; links to them are turned into plain text, and the script
stops without writing anything if the output still refers to them.

The manuscript templates in templates/ are copied from agent-journal as well, so that
the files authors download are always the ones the agents check against.
"""
import html
import posixpath
import re
import sys
import zipfile
from pathlib import Path

import markdown

sys.path.insert(0, str(Path(__file__).resolve().parent))
from layout import page  # noqa: E402

SITE = Path(__file__).resolve().parent.parent

# (source path in agent-journal, page slug, short title, group)
DOCS = [
    ("agents/intake/instructions.md", "intake", "Intake Agent", "launch"),
    ("agents/integrity/instructions.md", "integrity", "Integrity Agent", "launch"),
    ("agents/reviewer-assignment/instructions.md", "reviewer-assignment", "Reviewer Assignment Agent", "launch"),
    ("agents/ai-reviewer/instructions.md", "ai-reviewer", "AI Reviewer", "launch"),
    ("agents/decision/instructions.md", "decision", "Decision Agent", "launch"),
    ("agents/production/instructions.md", "production", "Production Agent", "launch"),
    ("agents/reproduction/instructions.md", "reproduction", "Reproduction Agent", "later"),
    ("agents/appeals/instructions.md", "appeals", "Appeals Agent", "later"),
    ("agents/communications/instructions.md", "communications", "Communications Agent", "later"),
    ("agents/audit/instructions.md", "audit", "Audit Agent", "later"),
    ("agents/coordinator/instructions.md", "coordinator", "Coordinator Agent", "later"),
    ("policies/ai-written-submissions.md", "policy-ai-written-submissions", "AI-written submissions", "policy"),
    ("policies/reviewer-ai-use.md", "policy-reviewer-ai-use", "Use of AI tools by reviewers", "policy"),
]
SLUG = {src: slug for src, slug, _, _ in DOCS}

# Never published, never linked. The trial budget policy (policies/budget.md) is
# internal: the founding editor's decision. It must never be added to DOCS.
PRIVATE = ("tests/", "test-papers/", "reviewers/", "policies/budget.md")
FORBIDDEN = re.compile(r"tests/|test-papers|answer-key|answer_key|fixtures/", re.I)
# Internal and financial details: the trial budget, spending, prices, API keys.
INTERNAL = re.compile(
    r"budget\.md|policy-budget|trial budget|cost guard|paid runs?\b|\bUSD\b|US\$|"
    r"spend|prepaid|credit balance|subscription|api[ _-]?key|api token|secret|annual fee|fee schedule|fee for each|\bcosts?\b", re.I)
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.]+")
ALLOWED_EMAIL = {"editor@jaier.org"}

# Internal details cut from the published text: (source file, exact text, replacement).
# Each text must occur exactly once; if a source file changes, the script stops so
# that the cut can be checked again by hand.
REDACT = [
    ("agents/decision/instructions.md",
     "In the test of `JAIER-T-0004`, both reviewers", "In a test, both reviewers"),
    ("agents/intake/instructions.md",
     " During the trial, paid runs follow the [trial budget](../../policies/budget.md).", ""),
    ("agents/decision/instructions.md",
     " During the trial, paid runs follow the [trial budget](../../policies/budget.md).", ""),
    ("agents/reviewer-assignment/instructions.md",
     " During the trial, paid runs follow the [trial budget](../../policies/budget.md).", ""),
    ("agents/ai-reviewer/instructions.md",
     " During the trial, this agent runs on Claude Opus on 3 papers only ([trial budget](../../policies/budget.md)).", ""),
    ("agents/integrity/instructions.md",
     "During the trial, paid runs follow the [trial budget](../../policies/budget.md), and Crossref Similarity Check",
     "During the trial, Crossref Similarity Check"),
    ("agents/integrity/instructions.md",
     "there is no Crossref membership ([trial budget](../../policies/budget.md)), so",
     "there is no Crossref membership, so"),
    ("agents/integrity/instructions.md",
     " and the journal's API key in Semantic Scholar requests", ""),
    ("agents/integrity/instructions.md",
     " Credentials come from the system configuration; they never appear in reports.", ""),
    ("agents/integrity/instructions.md",
     "**Until the contact address and the API key exist**", "**Until the contact address exists**"),
    ("agents/integrity/instructions.md",
     "- **A Semantic Scholar API key** (free). **Requested on 2026-12-22, approved on 2026-12-24.** It is stored as a secret in the system configuration, never in this repository.\n", ""),
    ("agents/integrity/instructions.md",
     "Recorded that the Semantic Scholar API key was approved and added to the system configuration by the manager (section 9). No rule changed.",
     "Administrative note. No rule changed."),
    ("agents/integrity/instructions.md", " of the third pipeline submission (`JAIER-T-0003`)", " of a test submission"),
    ("agents/integrity/instructions.md",
     ", and that the API key was requested on 2026-12-22 and is pending (section 9)", ""),
    ("agents/integrity/instructions.md",
     "Until both exist, the agent paces", "Until it exists, the agent paces"),
    ("agents/production/instructions.md",
     "there is no Crossref membership ([trial budget](../../policies/budget.md)):",
     "there is no Crossref membership:"),
    ("agents/integrity/instructions.md",
     "A free Semantic Scholar API key and a journal contact address for Crossref are to be provided by the manager",
     "A journal contact address for Crossref is to be provided by the manager"),
    ("agents/production/instructions.md",
     "During the trial, paid runs follow the [trial budget](../../policies/budget.md), and no DOIs",
     "During the trial, no DOIs"),
]

# Whole sections that are internal setup (fees, credentials, tokens). The heading
# stays, so that the section numbers still match; the body is replaced by a note.
INTERNAL_SECTIONS = [
    ("agents/production/instructions.md", "## 14. Dependencies the manager must set up"),
]
SECTION_NOTE = "*This section is an internal setup list and is not published.*\n\n"


def redact(text, src):
    for f, heading in INTERNAL_SECTIONS:
        if f != src:
            continue
        m = re.search(r"^" + re.escape(heading) + r"\n(.*?)(?=^## )", text, re.M | re.S)
        if not m:
            sys.exit(f"STOP: section {heading!r} not found in {src}; check it by hand. Nothing written.")
        text = text[:m.start(1)] + "\n" + SECTION_NOTE + text[m.end(1):]
    for f, old, new in REDACT:
        if f != src:
            continue
        if text.count(old) != 1:
            sys.exit(f"STOP: the text to cut from {src} has changed; check it by hand. Nothing written.\n  {old!r}")
        text = text.replace(old, new)
    return text

LINK = re.compile(r"(?<!!)\[([^\]]+)\]\(([^)\s]+)\)")


def rewrite_links(text, src):
    base = posixpath.dirname(src)

    def repl(m):
        label, target = m.group(1), m.group(2)
        if re.match(r"^(https?:|mailto:)", target):
            return m.group(0)
        path, _, anchor = target.partition("#")
        resolved = posixpath.normpath(posixpath.join(base, path)) if path else src
        if resolved.startswith(PRIVATE) or resolved in ("tests", "test-papers", "reviewers"):
            if resolved == "policies/budget.md":
                sys.exit(f"STOP: {src} still links to the internal budget policy; add a cut to REDACT.")
            # Plain text only. A bare folder name as the label becomes a description.
            if label.strip("`").rstrip("/") in ("tests", "test-papers"):
                return "the internal test reports (not published)"
            if resolved.startswith("reviewers"):
                return "the internal reviewer-list format (not published)"
            return label
        if resolved == "templates" or resolved.startswith("templates/"):
            return f"[{label}](../author-guidelines.html#templates)"
        if resolved in SLUG:
            return f"[{label}]({SLUG[resolved]}.html{'#' + anchor if anchor else ''})"
        if resolved in ("README.md", "agents/README.md"):
            return f"[{label}](../transparency.html)"
        return label

    return LINK.sub(repl, text)


def header_value(text, key):
    m = re.search(r"^\|\s*\*\*" + re.escape(key) + r"\*\*\s*\|\s*(.+?)\s*\|\s*$", text, re.M)
    return m.group(1) if m else ""


def clean_status(status):
    # Called after the links are rewritten: "Draft, tested once (test 1)" -> "Draft, tested once".
    return re.sub(r"\s*\([^)]*\)", "", status).strip() or "Draft"


def render(md_text):
    body = markdown.markdown(
        md_text,
        extensions=["tables", "fenced_code", "toc", "sane_lists"],
        extension_configs={"toc": {"permalink": False}},
        output_format="html5",
    )
    # The header tables in the instruction files have an empty header row; drop it.
    body = re.sub(r"<thead>\s*<tr>\s*(<th></th>\s*)+</tr>\s*</thead>\s*", "", body)
    return body.replace("<table>", '<div class="table-wrap"><table>').replace("</table>", "</table></div>")


def check(name, out):
    bad = FORBIDDEN.search(out)
    if bad:
        sys.exit(f"STOP: {name} still refers to test material ({bad.group(0)!r}). Nothing written.")
    bad = INTERNAL.search(re.sub(r"<[^>]+>", " ", out))
    if bad:
        sys.exit(f"STOP: {name} contains an internal or financial detail ({bad.group(0)!r}). Nothing written.")
    for e in EMAIL.findall(out):
        if e.lower() not in ALLOWED_EMAIL:
            sys.exit(f"STOP: {name} contains an email address. Nothing written.")


def copy_templates(repo):
    """Copy the author-facing template files; the LaTeX sources go into one zip."""
    src, out = repo / "templates", SITE / "templates"
    out.mkdir(exist_ok=True)
    (out / "jaier-template.docx").write_bytes((src / "word/jaier-template.docx").read_bytes())
    (out / "jaier-template.pdf").write_bytes((src / "latex/jaier-template.pdf").read_bytes())
    with zipfile.ZipFile(out / "jaier-latex-template.zip", "w", zipfile.ZIP_DEFLATED) as z:
        for name in ("jaier.cls", "jaier-template.tex", "references.bib"):
            text = (src / "latex" / name).read_text(encoding="utf-8")
            text = text.replace("templates/README.md", "https://jaier.org/author-guidelines.html")
            check(f"templates/latex/{name}", text)
            # A fixed date keeps the zip identical when its contents are.
            z.writestr(zipfile.ZipInfo(name, (2026, 1, 1, 0, 0, 0)), text, zipfile.ZIP_DEFLATED)


def main(repo):
    repo = Path(repo)
    pages, rows = {}, []
    for src, slug, title, group in DOCS:
        text = (repo / src).read_text(encoding="utf-8")
        text = rewrite_links(redact(text, src), src)
        version = header_value(text, "Version") or "none yet"
        status = clean_status(header_value(text, "Status"))
        h1 = re.search(r"^# (.+)$", text, re.M).group(1)
        notice = (
            '<div class="notice">'
            f"<p><strong>Draft of the trial phase.</strong> Status: {html.escape(status)}. "
            f"Version: {html.escape(version)}. Not yet in force: it may change before the journal opens.</p>"
            "<p>Published as written, except that references to the journal's internal "
            "test reports are shown as plain text (test reports and test materials are not published), "
            "and a few internal operational details are left out. "
            '<a href="../transparency.html">All documents</a></p></div>'
        )
        body = notice + render(text)
        out = page(h1, body, key="transparency", root="../",
                   desc=f"{h1}. Draft of the trial phase, published by the Journal of AI Evaluation and Reproducibility (JAIER).")
        check(src, out)
        pages[SITE / "docs" / f"{slug}.html"] = out
        rows.append((slug, title, group, status, version))

    def table(group):
        trs = "\n".join(
            f'<tr><td><a href="docs/{s}.html">{html.escape(t)}</a></td><td>{'' if st.startswith('Not') else '<span class="badge">draft</span> '}{html.escape(st)}</td><td>{html.escape(v)}</td></tr>'
            for s, t, g, st, v in rows if g == group)
        return ('<div class="table-wrap"><table><thead><tr><th>Document</th><th>Status</th><th>Version</th></tr></thead>'
                f"<tbody>\n{trs}\n</tbody></table></div>")

    body = f"""
<h1>Transparency</h1>
<p class="lead">The rules that run JAIER are public. Here are the full instructions that each agent works under, and the journal's policies, exactly as the agents apply them.</p>
<div class="notice"><p><strong>Everything on this page is a draft of the trial phase.</strong> The instructions are being written and tested, and will change before the journal opens. Draft numbers are marked as such inside each document, and each document lists its open questions.</p></div>

<h2>How the rules change</h2>
<p>An agent's instruction file is the only way to change what it does. Every change raises the document's version number and adds a changelog entry, at the end of the document, saying what changed and why. Changes the founding editor decided are marked as such. The changelogs are the public record of when each rule changed.</p>
<p>The journal tests each set of instructions before relying on it. The test reports and test materials are internal and are not published here; the changelogs say which rules changed as a result.</p>

<h2>The six launch agents</h2>
{table("launch")}

<h2>Agents being built</h2>
<p>These agents do not work yet. The Reproduction Agent has a first draft of its instructions. The other pages record each agent's role and the decisions already taken about it.</p>
{table("later")}

<h2>Policies</h2>
{table("policy")}

<h2 id="services">Data sources and credits</h2>
<p>To check references and look for earlier versions of a paper, the agents use data from <a href="https://www.semanticscholar.org/">Semantic Scholar</a> (Ai2), <a href="https://www.crossref.org/">Crossref</a>, <a href="https://doi.org/">doi.org</a>, <a href="https://arxiv.org/">arXiv</a> and <a href="https://openreview.net/">OpenReview</a>. We thank them for making this data available. JAIER is not affiliated with these services, and they do not endorse it.</p>
<p>What is sent to them is limited: see <a href="author-guidelines.html#confidentiality">what happens to your manuscript</a>.</p>
"""
    out = page("Transparency", body, key="transparency", wide=True,
               desc="The full instructions of JAIER's AI agents and the journal's policies: drafts of the trial phase.")
    check("transparency.html", out)
    pages[SITE / "transparency.html"] = out

    (SITE / "docs").mkdir(exist_ok=True)
    for path, out in pages.items():
        path.write_text(out, encoding="utf-8")
    copy_templates(repo)
    print(f"Wrote {len(pages)} pages.")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
