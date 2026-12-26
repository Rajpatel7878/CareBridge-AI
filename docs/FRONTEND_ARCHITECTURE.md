# Frontend Architecture - CareBridge AI

## 1. Purpose

This document defines the scalable React frontend architecture for CareBridge AI. It adapts the proposed structure to the existing project without replacing the Phase 1 foundation.

## 2. Directory Structure

```
frontend/
  src/
    app/                  # App shell, providers, router
    assets/               # Images, fonts
    components/           # Shared UI components
      ui/                 # Buttons, inputs, modals, badges
      layout/             # Navbar, Footer, Sidebar
    features/             # Feature modules
      auth/
      patient/
      doctor/
      admin/
      reports/
      appointments/
      referrals/
      followups/
      notifications/
      priorities/
      analytics/
    hooks/                # Shared hooks
    layouts/              # Page layouts (MainLayout)
    lib/                  # Utilities, API client, validation helpers
    services/             # API service functions
    types/                # TypeScript types
    utils/                # Pure helpers
    i18n/                 # Translation files and config
    routes/               # Route definitions and guards
    pages/                # Top-level page components
    styles/               # Global CSS
    test/                 # Test setup
```

The existing `components/`, `layouts/`, `pages/`, `services/`, `types/`, `hooks/`, `context/`, `styles/`, `assets/`, and `test/` folders are retained and extended.

## 3. Routing Strategy

- Use React Router 7 with nested routes.
- Public routes: home, about, contact, login, register.
- Protected routes wrapped by an auth guard that checks session and role.
- Role-based route groups: `/patient/*`, `/doctor/*`, `/admin/*`.
- Unknown routes render a 404 page.
- Route-level code splitting via `React.lazy` for dashboards.

## 4. Role-Based Navigation

- Navigation items are defined per role in a config object.
- Navbar renders items based on the authenticated user's role.
- Unauthorized routes redirect to a 403 or login page.
- Patient, doctor, and admin areas are visually separated by layout and color accents.

## 5. Component Organization

- Shared UI primitives in `components/ui/` (Button, Input, Modal, Badge, Spinner).
- Feature components live inside their feature folder.
- Pages compose feature components.
- Keep components small and focused; extract logic into hooks.

## 6. State Management Strategy

- Use React context for global concerns: auth user, language, theme.
- Use local component state for UI concerns.
- Use React Query (or a similar data-fetching library) only when needed; until then, use a small custom fetch hook with loading/error states. To avoid premature dependencies, data fetching starts with a simple API client and `useState`/`useEffect`, then upgrades if complexity grows.
- Server state and client state remain separate.

## 7. API Client Responsibilities

- Centralized API client in `lib/apiClient.ts`.
- Uses `fetch` with `credentials: 'include'` for same-origin cookies.
- Reads the CSRF cookie and adds `X-CSRF-Token` header to mutating requests.
- Normalizes errors into a typed error object.
- Handles 401 by redirecting to login.
- Base URL from `VITE_API_BASE_URL`.

## 8. Form Validation

- React Hook Form + Zod for forms with non-trivial validation (planned installation).
- Zod schemas mirror backend Pydantic schemas.
- Inline field errors and a summary error banner.
- Disable submit while pending; show spinner.

## 9. Loading and Error States

- Every data view handles loading, error, and empty states.
- Use skeleton placeholders for lists.
- Retry buttons on error.
- Global error boundary for unexpected failures.

## 10. Notifications

- In-app notification center in the navbar.
- Polling or WebSocket later; initially REST polling.
- Toast notifications for transient success/error feedback.

## 11. Language / Localization

- English and Hindi required.
- Use react-i18next (planned installation).
- Translation files under `i18n/locales/en.json` and `hi.json`.
- Language preference stored per user; fallback to browser or English.
- Language switching must not alter underlying records.

## 12. Accessibility

- Semantic HTML elements.
- ARIA labels on interactive controls.
- Keyboard navigation for modals and menus.
- Color contrast meeting WCAG AA.
- Focus management on route changes.
- Screen-reader friendly status messages.

## 13. Responsive Design

- Mobile-first Tailwind classes.
- Breakpoints: sm, md, lg, xl.
- Touch-friendly tap targets (min 44px).
- Collapsible navigation on small screens.

## 14. Error Handling

- API errors mapped to user-friendly messages.
- Form validation errors shown inline.
- Unexpected errors caught by error boundary with a fallback UI.
- No sensitive details in client-facing messages.

## 15. Security Considerations

- Never store tokens in localStorage; rely on HttpOnly cookies.
- CSRF token read from cookie and sent as header.
- Sanitize any rendered user content; avoid `dangerouslySetInnerHTML`.
- Validate all inputs on the client and server.

## 16. Testing Strategy

- Vitest + Testing Library.
- Unit tests for utilities and hooks.
- Component tests for shared UI.
- Integration tests for key flows.
- No end-to-end tests in Phase 3.

## 17. Implementation Boundary

Phase 3 does not implement the full frontend. This document is a design reference for Phases 5-20.
