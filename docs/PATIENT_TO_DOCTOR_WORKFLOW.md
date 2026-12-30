# Patient-to-Doctor Complete Workflow

## Journey summary

A patient registers or logs in → completes profile → views dashboard → uploads a synthetic medical document → backend validates and stores → patient grants AI consent → document extraction runs → AI analysis runs → patient views status → patient views report history → patient views doctor review info → patient can withdraw AI consent → withdrawal prevents future external AI processing → patient views appointments, referrals, follow-ups → patient receives notifications.

## Step-by-step

1. **Patient registers or logs in**
   - POST /api/v1/auth with email/password → session cookie set.
   - Frontend redirects to /patient dashboard.

2. **Patient completes their profile**
   - PATCH /api/v1/patients/profile with full_name, contact_phone, address.
   - Patient profile row created; account status defaults to active.

3. **Patient views their dashboard**
   - GET /api/v1/patients/dashboard → renders sidebar, summary cards, quick actions.

4. **Patient uploads a synthetic medical document**
   - POST /api/v1/reports/upload with synthetic PDF or image file.
   - Backend validates MIME type and size; stores file under backend storage.
   - Creates MedicalReport row with review_status=pending, upload_status=uploaded.

5. **Backend validates and stores the document securely**
   - File path outside frontend public directory.
   - Validation passes; report persisted.

6. **Patient grants the appropriate consent for external AI processing**
   - Patient sees consent toggle on report card.
   - POST /api/v1/consents with consent_type=external_ai, granted=true/false.
   - When granted=false, AI analysis steps 8-9 are skipped.

7. **Document extraction runs**
   - Backend triggers document_processing service.
   - PDF text extraction or OCR for images/scanned PDFs.
   - Result stored in document_processing_record.

8. **AI analysis runs using the available supported provider**
   - If simulated mode: analysis runs via internal mock with clearly labeled simulated output.
   - If real provider available (Gemini): analysis runs with real provider; simulated mode fallback if unavailable.
   - Notation: real Gemini calls not available on this host; safe unavailable-provider behavior tested.

9. **Simulated and real AI modes remain clearly distinguished**
   - All AI analysis results include source/provider metadata.
   - UI labels indicate simulated vs real provider.
   - No clinical diagnosis or treatment recommendations generated.

10. **Patient views extraction and analysis status**
    - GET /api/v1/reports/{id} → status fields: extraction_status, analysis_status.

11. **Patient views report history**
    - GET /api/v1/reports → list of all reports with status and timestamps.

12. **Patient views relevant doctor review information**
    - GET /api/v1/reviews → reviews tied to assigned doctor.
    - Doctor's clinical notes visible if review_status=reviewed.

13. **Patient can withdraw external AI processing consent**
    - PATCH /api/v1/consents with granted=false.
    - Future AI analysis calls blocked; existing analysis results preserved.

14. **Withdrawal prevents future external AI processing**
    - Backend checks consent before running any external AI step.
    - Without consent, analysis returns unavailable-provider response.

15. **Patient can view their appointments, referrals and follow-ups**
    - GET /api/v1/appointments → list with status.
    - GET /api/v1/referrals → list with status.
    - GET /api/v1/follow-ups → list with status.

16. **Patient receives appropriate notifications**
    - Notifications stored; visible on dashboard.
    - Triggered by report upload, review completion, referral creation, appointment changes.

## Security checks

- Patient cannot access another patient's reports.
- Doctor access to reports respects consent and assignment rules.
- Admin-only endpoints return 403 for patient/doctor.