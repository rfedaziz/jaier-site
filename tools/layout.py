"""Shared page layout for the JAIER site (header, navigation, footer).
The pages are plain HTML; this is used only when regenerating them by hand."""
NAV = [
    ("index.html", "Home", "home"),
    ("aims-and-scope.html", "Aims and scope", "aims"),
    ("author-guidelines.html", "For authors", "authors"),
    ("editorial-office.html", "Editorial office", "office"),
    ("peer-review.html", "Peer review", "review"),
    ("policies.html", "Policies", "policies"),
    ("transparency.html", "Transparency", "transparency"),
    ("contact.html", "Contact", "contact"),
]

def page(title, body, key="", desc="", root="", wide=False):
    nav = "\n".join(
        f'      <li><a href="{root}{href}"{" aria-current=\"page\"" if k == key else ""}>{label}</a></li>'
        for href, label, k in NAV)
    full_title = "JAIER: Journal of AI Evaluation and Reproducibility" if key == "home" else f"{title} | JAIER"
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{full_title}</title>
<meta name="description" content="{desc}">
<link rel="icon" href="{root}jaier-logo-icon.svg" type="image/svg+xml">
<link rel="stylesheet" href="{root}assets/style.css">
</head>
<body>
<a class="skip" href="#main">Skip to content</a>
<div class="status-bar"><strong>Trial phase.</strong> Not yet accepting submissions.</div>
<header class="site-header">
  <div class="inner">
    <a class="brand" href="{root}index.html">
      <img src="{root}jaier-logo-icon.svg" alt="" width="44" height="44">
      <span class="name"><b>JAIER</b>Journal of AI Evaluation and Reproducibility</span>
    </a>
    <nav class="nav" aria-label="Main">
      <ul>
{nav}
      </ul>
    </nav>
  </div>
</header>
<main id="main"{' class="wide"' if wide else ''}>
{body.strip()}
</main>
<footer class="site-footer">
  <div class="inner">
    <p>Journal of AI Evaluation and Reproducibility (JAIER). Diamond open access: no fees to publish or to read.</p>
    <p>Contact: <a href="mailto:editor@jaier.org">editor@jaier.org</a></p>
    <p>All policies and agent instructions are drafts of the trial phase.</p>
  </div>
</footer>
<!-- Cloudflare Web Analytics --><script type='module' src='https://static.cloudflareinsights.com/beacon.min.js' data-cf-beacon='{{"token": "079bc6a487714c56a8fc13a73759a346"}}'></script><!-- End Cloudflare Web Analytics -->
</body>
</html>
"""
