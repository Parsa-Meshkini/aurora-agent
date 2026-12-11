# Security Policy

## Reporting a vulnerability

Please **don't open a public issue** for security problems. Instead, either:

- use GitHub's [private vulnerability reporting](https://github.com/Parsa-Meshkini/aurora-agent/security/advisories/new), or
- email **parsa@parsameshkini.com** with "Aurora security" in the subject.

Include what you found, how to reproduce it, and the impact you expect. I'll
acknowledge reports within 72 hours and keep you updated until it's resolved.

## Scope

In scope: the code in this repository and the deployment at
https://aurora.parsameshkini.com (API abuse, rate-limit bypasses, prompt
injection that leaks configuration, XSS, header misconfiguration, etc.).

Out of scope: volumetric DoS, social engineering, and issues in Google Gemini
itself.

## Supported versions

Only the latest commit on `main` (what's deployed) receives fixes.
