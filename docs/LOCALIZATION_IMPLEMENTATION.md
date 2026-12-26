# Localization Implementation - CareBridge AI

## 1. Library

- react-i18next + i18next (installed in Phase 4).

## 2. Structure

- `frontend/src/i18n/index.ts` - initialization and `setLanguage`.
- `frontend/src/i18n/en.json` - English strings.
- `frontend/src/i18n/hi.json` - Hindi strings.

## 3. Usage

- Components use `useTranslation()` and `t('key')`.
- Language switcher in public Navbar and shared TopNav.
- Preference stored in localStorage under `cb_language`.

## 4. Coverage

- English and Hindi keys for public pages, dashboards, forms, and shared components.
- Some labels (e.g., specialty) remain English-only and are documented as limitations.

## 5. Limitations

- Not all dynamic content is translated.
- Date/number formatting uses default browser formatting.