# ADR-0001: React and Vite Frontend

## Decision Title
Use React with Vite for the frontend.

## Context
The project needs a modern, maintainable frontend. Phase 1 already scaffolded React + Vite + TypeScript + Tailwind.

## Options Considered
- React + Vite (chosen).
- Next.js (SSR not needed; adds complexity).
- Vue + Vite (would discard Phase 1 work).

## Decision
Use React + Vite + TypeScript + Tailwind CSS.

## Reasoning
Already implemented in Phase 1; team familiarity; fast dev experience; large ecosystem.

## Consequences
- Client-side routing only.
- No SSR; SEO handled later if needed.

## Risks
- Node.js v26 tooling edge cases.
- Bundle size management for dashboards.

## Future Review Conditions
- If SEO or SSR becomes a hard requirement, reconsider Next.js.
