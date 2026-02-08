---
id: "004"
title: "Fix sign-in page dark theme input styling"
stage: "green"
date: "2026-01-05"
surface: "agent"
model: "sonnet-4-5-20250929"
feature: "none"
branch: "001-phase2-backend-spec"
user: "Human"
command: "sp.implement"
labels: ["frontend", "styling", "dark-theme", "accessibility"]
links:
  spec: "null"
  ticket: "null"
  adr: "null"
  pr: "null"
files:
  - "components/Input.tsx (created)"
  - "app/globals.css (modified)"
  - "app/login/page.tsx (modified)"
tests: []
---

## Prompt

Fix the sign-in page input styling so that typed text is clearly visible,
especially in dark theme mode.

Context:
- Frontend uses Next.js 14 with Tailwind CSS.
- Dark theme is enabled.
- Issue: When typing email/password on the sign-in page, the input text is not visible
  because text color and background color are the same or too similar.

Your Task:

1. Input Text Visibility (CRITICAL)
   - Ensure all form inputs have:
     - Explicit text color (`text-*`)
     - Explicit background color (`bg-*`)
   - Typed text must be clearly visible in all states:
     - Default
     - Focus
     - Hover
     - Disabled

2. Dark Theme Safe Defaults
   Apply these principles:
   - Background: dark (e.g. `bg-zinc-900`, `bg-slate-900`)
   - Input surface: slightly lighter dark (e.g. `bg-zinc-800`)
   - Text color: light (`text-white` or `text-slate-100`)
   - Placeholder text: muted (`placeholder:text-slate-400`)

3. Focus & Border States
   - Add visible focus styles:
     - `focus:outline-none`
     - `focus:ring-2`
     - `focus:ring-indigo-500` (or primary accent)
   - Border should be visible in dark mode:
     - `border border-zinc-700`

4. Autofill & Browser Styles
   - Handle browser autofill (Chrome):
     - Ensure autofill text remains visible
     - Override autofill background if needed

5. Consistency Rule
   - Create a reusable input style or component.
   - Ensure the same styling is used across:
     - Login
     - Signup
     - Any future forms

6. Skills & Agents Usage
   - Use Tailwind Styling Skill to fix input colors properly.
   - Use Color Palette Skill to ensure dark-theme contrast.
   - Frontend Developer Agent must apply changes consistently.

Rules:
- Do NOT change authentication logic.
- Do NOT change backend behavior.
- Fix only UI/UX styling.
- Avoid inline styles; use Tailwind utilities only.

Expected Outcome:
- Email and password text is clearly visible while typing.
- Inputs look clean, professional, and readable.
- Dark theme maintains proper contrast.
- No white-on-white or black-on-black text issues remain.

## Response snapshot

Created reusable Input component (`components/Input.tsx`) with dark theme styling:
- Background: `bg-zinc-800` for inputs
- Text color: `text-white` for typed text
- Placeholder: `placeholder:text-zinc-400`
- Border: `border-zinc-600` (hover: `border-zinc-500`)
- Focus ring: `focus:ring-2 focus:ring-indigo-500`

Updated login page (`app/login/page.tsx`) with dark theme:
- Page background: `bg-zinc-900`
- Card background: `bg-zinc-800` with `border-zinc-700`
- All text updated to light colors for contrast
- Replaced inline input styles with reusable Input component

Added autofill styles to `app/globals.css`:
- Ensures Chrome autofill text remains white
- Overrides autofill background with dark color

## Outcome

- ✅ Impact: Fixed input text visibility in dark theme mode
- 🧪 Tests: None (UI styling change)
- 📁 Files: Created 1, modified 2 files
- 🔁 Next prompts: Apply Input component to signup page when created
- 🧠 Reflection: Created reusable Input component following dark theme best practices for consistency across forms
