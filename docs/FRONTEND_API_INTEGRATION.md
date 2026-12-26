# Frontend API Integration - CareBridge AI

## 1. API Client

- `frontend/src/services/apiClient.ts` provides `api.get/post/put/patch/delete`.
- Base URL from `VITE_API_BASE_URL`.
- Uses `credentials: 'include'` for same-origin cookies.
- Reads CSRF cookie and sends `X-CSRF-Token` header on mutating requests.
- 15-second timeout via AbortController.
- Normalizes errors into `ApiError`.

## 2. CSRF Integration Point

- `getCsrfToken()` reads the `csrf_token` cookie.
- Header added only for non-safe methods.

## 3. Mock vs Real

- Mock services live in `mockService.ts` and use the same client.
- Real backend integration occurs in later phases.