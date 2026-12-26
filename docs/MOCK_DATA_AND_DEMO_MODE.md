# Mock Data and Demo Mode - CareBridge AI

## 1. Approach

- Centralized synthetic data in `frontend/src/services/mockData.ts`.
- Mock service layer in `frontend/src/services/mockService.ts` wraps the real API client.
- All demo data is clearly labelled in the UI via the "Demonstration mode" badge.

## 2. Rules

- No real patient information.
- No sensitive data in browser storage.
- Mock services are separate from the real API client (`apiClient.ts`).
- Future phases replace mock services with real API calls.

## 3. Limitations

- Mock interactions (upload, save, verify) are non-functional and labelled as demonstration.
- No backend connection in Phase 4.