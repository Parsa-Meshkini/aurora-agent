// Turn the portfolio site's data module into an Aurora knowledge file.
//
//   node scripts/portfolio_to_knowledge.mjs ../parsa-portfolio/frontend/lib/data.ts
//
// Writes backend/knowledge/portfolio.md. The portfolio's lib/data.ts is the
// single source of truth for parsameshkini.com, so rerun this whenever it changes.
// (Node 22.18+ can import the .ts file directly.)
import { writeFileSync } from "node:fs";
import { resolve } from "node:path";
import { pathToFileURL } from "node:url";

const source = process.argv[2];
if (!source) {
  console.error("usage: node scripts/portfolio_to_knowledge.mjs <path to portfolio lib/data.ts>");
  process.exit(1);
}
const site = await import(pathToFileURL(resolve(source)).href);
const { profile, about, education, projects, skillGroups, workExperience, leadership, certifications } = site;
const SITE = "https://www.parsameshkini.com";

const bullets = (items) => items.map((item) => `- ${item}`).join("\n");
const timeline = (items) =>
  items.map((t) => `### ${t.role}, ${t.org} (${t.period.replace(" — ", " to ")})\n\n${bullets(t.points)}`).join("\n\n");

function project(p) {
  const lines = [`### ${p.name}: ${p.tagline}`, "", p.description, "", `Stack: ${p.stack.join(", ")}.`];
  if (p.github) lines.push(`Code: ${p.github}`);
  if (p.demo) lines.push(`Demo: ${new URL(p.demo, SITE).href}`);
  if (!p.github) lines.push("Internal tool (no public code).");
  const cs = p.caseStudy;
  if (cs) {
    lines.push(
      "",
      `**Problem.** ${cs.problem}`,
      "",
      `**Approach.** ${cs.approach}`,
      "",
      `**Architecture.** ${cs.architecture.join("; ")}.`,
      "",
      `**Challenges.** ${cs.challenges}`,
      "",
      `**Outcome.** ${cs.outcome}`
    );
  }
  return lines.join("\n");
}

const markdown = `---
title: Portfolio (parsameshkini.com)
url: ${SITE}
---
# ${profile.name}

${profile.headline} ${profile.subhead}

Based in ${profile.location}. ${profile.availability}. Currently building: ${profile.currentlyBuilding}.

## About

${about.paragraphs.join("\n\n")}

What drives him: "${about.whatDrivesMe}"

## Education

${education.program}, ${education.school} (${education.location}), ${education.status.replace(" — ", " to ")}.

## Work experience

${timeline(workExperience)}

## Leadership and volunteering

${timeline(leadership)}

## Projects

${projects.map(project).join("\n\n")}

## Skills

${skillGroups.map((g) => `- **${g.tier}** (${g.description.toLowerCase()}): ${g.items.join(", ")}`).join("\n")}

## Certifications

${bullets(certifications.map((c) => `${c.name}, ${c.issuer}, issued ${c.issued}${c.notes ? ` (${c.notes})` : ""}`))}

## Contact

Email ${profile.email} · LinkedIn ${profile.linkedin} · GitHub ${profile.github} · Résumé ${profile.resumeUrl}
`;

const out = new URL("../backend/knowledge/portfolio.md", import.meta.url);
writeFileSync(out, markdown);
console.log(`wrote backend/knowledge/portfolio.md (${markdown.length} chars, ${projects.length} projects)`);
