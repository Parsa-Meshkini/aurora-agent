# Aurora's knowledge base

Every `*.md` file here (except this one) is a source Aurora can search and cite.
On each question the most relevant sections are sent to the model, and the reply
links back to the source it used.

- `github-*.md` files are generated from public GitHub READMEs. Refresh them with
  `python manage.py sync_knowledge` (or `sync_knowledge <repo>` for one repo).
- `portfolio.md` is generated from the portfolio site's single source of truth
  (`parsa-portfolio/frontend/lib/data.ts`). Regenerate it after the site changes:
  `node scripts/portfolio_to_knowledge.mjs ../parsa-portfolio/frontend/lib/data.ts`
- Add your own files for anything else, such as a résumé, project write-ups or a
  "now" page. Start each file with a header, and split it into `##` sections:

```markdown
---
title: Résumé
url: https://www.parsameshkini.com/resume.pdf
---
## Experience
...
```

Everything here is public: visitors can see these passages through Aurora's
answers, so don't add anything private.
