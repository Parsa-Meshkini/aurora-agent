---
title: Portfolio (parsameshkini.com)
url: https://www.parsameshkini.com
---
# Parsa Meshkini

Computer Science student building backend systems and automation tools to solve real operational problems in IT, finance, and operations. Specializing in Python, Django, and FastAPI, with hands-on IT systems administration, Moodle administration, and workflow automation alongside the engineering.

Based in Toronto, Canada. Available for opportunities. Currently building: Backend Systems & Automation.

## About

I'm a Computer Science student at York University building backend systems and tools in Python, Django, FastAPI, and React, focused on solving real operational problems rather than academic ones.

Currently, I work as an IT & Systems Operations Specialist at Ontario International High School, where I administer Moodle, manage user access and permissions, troubleshoot day-to-day technology issues, and maintain technical documentation.

As Finance Director at Hack the 6ix, I lead financial operations and built an internal Finance Bot that automates approval workflows, transaction tracking, and team communication. It cuts down manual admin work for Canada's largest student-run summer hackathon.

At Bready Café, I built two tools that are still in active daily use: a waste-tracking application that structures product-loss data for better forecasting, and a centralized inventory reporting system for stock counts and purchasing decisions.

I hold a Google IT Support Specialization (Mar 2026) and a Meta Back-End Developer certification (Oct 2025), and I keep growing in both software engineering and IT operations.

What drives him: "Transforming complex problems into elegant, maintainable solutions."

## Education

Honours Bachelor of Science, Computer Science, York University (Toronto, Canada), Jan 2025 to Jan 2029.

## Work experience

### IT & Systems Operations Specialist, Ontario International High School (Aug 2026 to Present)

- Provide IT and systems support across the organization: troubleshooting, user access and permissions management, and day-to-day technology needs.
- Administer Moodle LMS: user management, course configuration, permissions, and content troubleshooting.
- Support internal systems and operational workflows; identify reliability and efficiency improvements.
- Maintain technical documentation and standardized processes.

### Finance Director, Hack the 6ix (Aug 2026 to Present)

- Built an internal Finance Bot automating approval workflows, transaction tracking, and team communication for Canada's largest student-run summer hackathon.
- Lead financial operations: budgeting, planning, expense management, reconciliation, and reporting.
- Manage sponsor payments and expenses across Stripe, Float, and banking records.
- Collaborate with executive and departmental teams on budget alignment and spending approval.

### Finance Executive, Hack the 6ix (Sep 2025 to Aug 2026)

- Supported financial operations including budgeting, expense tracking, reconciliation, and reporting.
- Managed financial records across Stripe, Float, banking, sponsor payments, and reimbursements. Promoted to Finance Director in Aug 2026.

### Supervisor, Bready Café (May 2026 to Present)

- Built a waste-tracking application for structured product-loss data entry and better operational forecasting.
- Built and maintain a centralized inventory reporting system for stock visibility and purchasing decisions; both tools actively used by staff.
- Supervise daily café operations: staff scheduling, inventory management, customer service, and opening/closing workflows.

### Assistant Manager, Paris Baguette Canada (Jul 2025 to Jul 2026)

- Led daily operations and supervised team members during peak service hours, ensuring consistent quality and workflow efficiency.
- Managed inventory, vendor relationships, and operational reliability across shifts.

### Assistant Manager & Barista, Mos Mos Coffee (Jan 2025 to Jul 2025)

- Coordinated team schedules and training while maintaining high-quality service standards in a fast-paced environment.

## Leadership and volunteering

### Vice President of Administration, York Science Collective (May 2025 to May 2026)

- Oversee operational and administrative workflows for a student executive team: scheduling systems, internal communications, and document management.
- Track budget allocations and coordinate cross-team efforts for science-focused student events.
- Facilitate communication between executive members and departments to keep initiatives on track.

## Projects

### Jarvis: Autonomous AI Assistant

An AI-powered autonomous assistant that searches businesses, places voice calls, manages bookings, checks Google Calendar availability, and executes multi-step tasks on its own using GPT-4o-mini.

Stack: FastAPI, Python, React, Vite, Tailwind CSS, PostgreSQL, Redis, Docker, Twilio, ElevenLabs, Google Maps API, Google Calendar API, OpenAI.
Code: https://github.com/Parsa-Meshkini/Jarvis

**Problem.** Booking a table, a haircut, or a service call still means finding a number, calling, and negotiating a time by voice. That loop doesn't fit into how most people actually plan their day, and it doesn't scale to "handle this for me" requests.

**Approach.** Jarvis takes a task in plain language, plans the steps needed to complete it, and executes them autonomously: searching for the right business, placing a real voice call through Twilio with an ElevenLabs voice, and cross-checking the result against Google Calendar before confirming anything back to the user.

**Architecture.** React + Vite client; FastAPI orchestration layer; GPT-4o-mini task planning & reasoning; Google Maps API: business search; Twilio + ElevenLabs: outbound voice calls; Google Calendar API: availability checks; PostgreSQL + Redis: task & session state.

**Challenges.** Coordinating several external services (voice, maps, calendar) behind a single agent loop meant designing for partial failure (a call can drop, a slot can already be booked) without the assistant confidently reporting a false success.

**Outcome.** A working end-to-end agent that can be handed a real task ("find a barber near me open this weekend and book 2pm Saturday") and carry it out across multiple services with no further input.

### Aurora Agent: AI Personal Assistant

An AI personal assistant with a React frontend and a Django REST backend, using Google's Gemini API for real-time, contextual conversations.

Stack: React, Django, Gemini API, REST APIs, Render.
Code: https://github.com/parsa-meshkini/aurora-agent

**Problem.** Most assistant demos are either a bare chat window with no backend, or a backend with no real interface. Neither shows how a conversational AI feature actually gets served in production.

**Approach.** Aurora pairs a Django REST API (which owns prompt construction, conversation history, and the Gemini API call) with a React frontend that handles streaming state and renders responses as they arrive.

**Architecture.** React interface; Django REST API; Prompt & context assembly; Google Gemini API; Response streamed back to React.

**Challenges.** Keeping conversation context consistent across requests while the frontend and backend are deployed and scaled independently on Render.

**Outcome.** A deployed assistant that holds context across a real conversation, with the AI logic cleanly separated from the interface layer.

### Student Enrollment System: Full-Stack Enrollment Platform

A full-stack platform with authentication, course enrollment, and seat management built for educational institutions.

Stack: React, Django REST, PostgreSQL, Tailwind, Docker.
Code: https://github.com/parsa-meshkini/student-enrollment-system

### WeatherPulse: Weather & Air Quality Platform

A weather platform delivering forecasts, AQI insights, alerts, and saved locations backed by real-time data.

Stack: React, Django, Redis, SendGrid, Tailwind.
Code: https://github.com/parsa-meshkini/weatherpulse

### Hack the 6ix Finance Bot: Finance Automation Bot

An internal Slack automation bot for Hack the 6ix's finance team, handling approval workflows, transaction tracking, and team communication. It cuts down manual admin work during Canada's largest student-run summer hackathon.

Stack: Python, Slack SDK.
Internal tool (no public code).

### Bready Café Ops Tools: Café Operations System

Two internal tools built for daily café operations: a waste-tracking app for logging product loss and improving forecasting, and a centralized inventory reporting system for stock counts and purchasing decisions. Both actively used by staff.

Stack: React, Django, FastAPI, PostgreSQL.
Internal tool (no public code).

### Mini Game Project: Browser Games

Four interactive browser games (Tic-Tac-Toe, Memory Match, Snake, and Rock Paper Scissors) built with React and no external libraries.

Stack: React, TypeScript, Tailwind CSS.
Code: https://github.com/parsa-meshkini?tab=repositories
Demo: https://www.parsameshkini.com/games

## Skills

- **Primary** (what i reach for first): Python, Django, Django REST Framework, PostgreSQL, Git / GitHub
- **Strong** (comfortable building production features): React, JavaScript, TypeScript, SQL, FastAPI, Docker, Tailwind CSS
- **Working With** (applied on real projects, still growing): Redis, CI/CD, Java, Linux, Postman, JWT Auth, Google APIs, OpenAI API, SQLite, IT Support, Systems Administration, Moodle Administration, Google Workspace, Troubleshooting, Workflow Automation

## Certifications

- Google IT Support Specialization, Google, issued Mar 2026
- Meta Back-End Developer, Meta, issued Oct 2025 (Python, Django)

## Contact

Email parsa@parsameshkini.com · LinkedIn https://linkedin.com/in/parsameshkini · GitHub https://github.com/Parsa-Meshkini · Résumé https://www.parsameshkini.com/ParsaMeshkiniResume.pdf
