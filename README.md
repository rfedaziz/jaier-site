# jaier-site

The public website of the **Journal of AI Evaluation and Reproducibility (JAIER)**.

Plain static HTML and one CSS file. GitHub Pages serves the files as they are: there is no build step (`.nojekyll` turns off GitHub's own Jekyll processing).

## Pages

| File | Page |
|---|---|
| `index.html` | Home |
| `aims-and-scope.html` | Aims and scope, the seven article types |
| `author-guidelines.html`, `templates/` | Author guidelines and the manuscript templates (copied from `agent-journal` by `tools/sync_docs.py`) |
| `editorial-office.html` | The agents, the founding editor, the reviewers |
| `peer-review.html` | Peer review process and decision rules |
| `policies.html` | AI-written submissions, ethics, corrections, appeals, licensing, fees, archiving |
| `transparency.html`, `docs/` | The full agent instructions and policies (drafts of the trial phase) |
| `contact.html` | Contact |
| `assets/style.css` | The only stylesheet |
| `jaier-logo-seal.svg`, `jaier-logo-icon.svg` | Logo; the icon is also the browser tab icon |

To change a page, edit its HTML directly. The header and footer are repeated in each page; `tools/layout.py` holds the same markup.

## Updating the agent instructions and policies

The pages in `docs/` and `transparency.html` are generated from the journal's instruction repository (`agent-journal`). When the instructions change, regenerate them by hand and commit the result:

```bash
pip install markdown
python3 tools/sync_docs.py /path/to/agent-journal
```

The script publishes only the instruction and policy files it lists. It never reads `test-papers/`, `tests/` or answer keys, turns links to them into plain text, and stops without writing anything if the output still refers to test material or contains an email address other than the journal's, or an internal or financial detail.

## Rules for this site

- Nothing from `test-papers/`, `tests/` or answer keys is ever published here.
- No personal data. The reviewer list is never published. The only personal details on the site are the founding editor's name and ORCID iD.
- No internal or financial details. The trial budget policy (`policies/budget.md`) is internal and is never published; `tools/sync_docs.py` cuts the few internal passages from the instructions (budget, credentials, the internal setup list) and stops if any are left.
