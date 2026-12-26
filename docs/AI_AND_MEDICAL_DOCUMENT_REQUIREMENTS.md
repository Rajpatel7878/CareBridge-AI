# AI and Medical Document Requirements - CareBridge AI

## 1. Supported Intended Inputs

- Readable PDF.
- Scanned PDF.
- Medical report image.

## 2. Document Processing Requirements

### File Validation

- Validate file type.
- Validate file size.
- Validate file integrity.
- Reject unsupported files with a clear message.

### File Size and Format Policies

- Exact limits will be finalized in technical design.
- Limits must balance usability and system safety.

### Extraction Status

Each report must show one of these statuses:

- Uploaded
- Pending consent
- Processing
- Extracted
- OCR failed
- AI available
- AI unavailable
- Reviewed

### OCR Failure Handling

- OCR failures must be visible.
- The system must not silently mark a failed extraction as successful.
- Manual review may be required after OCR failure.

### Original File Preservation

- The original file must be preserved.
- Processing results must link to the original file.
- File access must follow permission rules.

### Secure Access Requirements

- Only authorized users may access report files.
- Access must be audited where required.
- Document access must follow least privilege.

### Processing History

- Upload time.
- Consent time.
- Processing start and completion times.
- OCR status.
- AI status.
- Review status.

## 3. AI Behavior Requirements

The AI system must:

1. Process report content only after appropriate explicit informed consent.
2. Use backend-only credentials.
3. Never expose API keys to the frontend.
4. Clearly distinguish extracted facts from AI-generated explanations.
5. Avoid inventing medical values or reference ranges.
6. Clearly communicate uncertainty.
7. Never claim that a simulated response is a real AI analysis.
8. Never diagnose or prescribe.
9. Handle service failures safely.
10. Allow doctor review.

## 4. Simulation Rule

Synthetic sample reports may use clearly labelled simulated analysis. For real uploaded reports, if real AI processing is unavailable, the system must not fabricate patient-specific findings. It must state that automated AI analysis is unavailable.

## 5. Consent Requirements

Consent must explain:

- What processing is proposed.
- Why it is needed.
- Whether external AI services are involved.
- What information may be transmitted.

Consent must include:

- Consent recording.
- Timestamp.
- Consent scope.
- Withdrawal handling.
- Processing restrictions after withdrawal.

## 6. Consent Withdrawal

- Withdrawal must be recorded.
- New AI processing must stop after withdrawal.
- Existing records must preserve history.
- The system must not imply that withdrawal removes already completed lawful processing unless policy says otherwise.

## 7. AI Safety Boundaries

- AI output must be labelled as explanation, not diagnosis.
- AI output must show uncertainty.
- AI output must not replace doctor review.
- AI output must not create treatment recommendations.
- AI output must not be used as the sole basis for clinical action.
