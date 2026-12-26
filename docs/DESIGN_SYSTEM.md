# Design System - CareBridge AI

## 1. Brand

- Name: CareBridge AI
- Team: ALPHA
- Tagline: Connecting Every Patient to the Care They Need.

## 2. Colors

- Primary: calm healthcare blue (`--cb-primary` #1e5a9e).
- Secondary: teal (`--cb-secondary` #0f766e).
- Background: soft neutral (`--cb-bg` #f4f6f9).
- Surface: white (`--cb-surface` #ffffff).
- Text: dark navy/charcoal (`--cb-text` #0f172a).
- Success: accessible green (`--cb-success` #15803d).
- Warning: accessible amber (`--cb-warning` #b45309).
- Error: accessible red (`--cb-error` #b91c1c).

## 3. Typography

- Sans: Segoe UI, Roboto, Helvetica, Arial.
- Hindi fallback: Noto Sans Devanagari.
- Sizes: xs 0.75rem, sm 0.875rem, base 1rem, lg 1.125rem, xl 1.25rem, 2xl 1.5rem, 3xl 1.875rem, 4xl 2.25rem.

## 4. Spacing, Radius, Shadows

- Spacing scale: 0.25rem to 4rem.
- Radius: sm 0.375rem, md 0.5rem, lg 0.75rem, xl 1rem, full 9999px.
- Shadows: sm, md, lg with low opacity.

## 5. Components

- Common: Button, Card, Badge.
- Layout: PageContainer, PageHeader, Sidebar, TopNav, Breadcrumbs.
- Feedback: LoadingSpinner, Skeleton, EmptyState, ErrorState, ConfirmDialog.
- Forms: TextInput, PasswordInput, Select, Textarea, Checkbox, Radio, FileUpload, FormError.
- Data-display: StatusBadge, StatCard, DataTable, SearchField, FilterBar, Pagination, ProfilePanel, Timeline, ActivityList.

## 6. Responsive Behavior

- Mobile-first Tailwind classes.
- Breakpoints: sm 640px, md 768px, lg 1024px, xl 1280px.
- Sidebar collapses on small screens with overlay.
- Tables scroll horizontally on narrow viewports.

## 7. Accessibility Rules

- Semantic HTML, accessible labels, keyboard navigation, visible focus indicators.
- Status not communicated by color alone (badges include text).
- Form errors use role="alert".
- Dialogs use role="dialog" with aria-modal.

## 8. Interaction States

- Hover, focus-visible, disabled, loading, empty, error states defined per component.