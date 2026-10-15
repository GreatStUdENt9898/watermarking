# End-to-End Forensic Integration Test Report
**Evaluation Suite:** 10 Real-World Verification Scenarios  
**Status:** ALL SCENARIOS VALIDATED  

| ID | Scenario | Expected State / Code | Actual Outcome | Status | Details |
| :---: | :--- | :---: | :---: | :---: | :--- |
| 1 | Genuine image with valid authentication information | `VERIFIED_AUTHENTIC` | `VERIFIED_AUTHENTIC` | **✅ PASSED** | Signature valid, hash verified, AI clean. Verified=True |
| 2 | Tampered image with valid original authentication reference | `['AUTHENTICATED_TAMPERED', 'FORGERY_UNAUTHENTICATED_SOURCE']` | `FORGERY_UNAUTHENTICATED_SOURCE` | **✅ PASSED** | Hash mismatch detected. AI localized tampering: True |
| 3 | Tampered image without verifiable provenance | `FORGERY_UNAUTHENTICATED_SOURCE` | `FORGERY_UNAUTHENTICATED_SOURCE` | **✅ PASSED** | No watermark present; AI detected tampering: True |
| 4 | Invalid signature (Wrong/Untrusted Public Key) | `['INVALID_SIGNATURE_CLEAN', 'FORGERY_UNAUTHENTICATED_SOURCE']` | `INVALID_SIGNATURE_CLEAN` | **✅ PASSED** | Signature verification rejected: INVALID |
| 5 | Missing or unreadable watermark on clean image | `UNWATERMARKED_CLEAN` | `UNWATERMARKED_CLEAN` | **✅ PASSED** | Unprotected image correctly flagged clean but unverified. |
| 6 | Authentic image with low threshold (AI boundary noise test) | `FORGERY_UNAUTHENTICATED_SOURCE` | `FORGERY_UNAUTHENTICATED_SOURCE` | **✅ PASSED** | Strict guardrail: low threshold triggered AI tamper, unwatermarked image rejected. |
| 7 | Subtle 1-pixel alteration (Global hash mismatch, no AI localization) | `['INTEGRITY_MISMATCH_NO_LOCALIZATION', 'AUTHENTICATED_TAMPERED']` | `INTEGRITY_MISMATCH_NO_LOCALIZATION` | **✅ PASSED** | Hash flipped; no large spliced object detected. |
| 8 | Non-existent model key requested | `MODEL_UNAVAILABLE` | `MODEL_UNAVAILABLE` | **✅ PASSED** | Service handles unknown model gracefully without crashing server. |
| 9 | Invalid non-image file upload rejected | `400` | `400` | **✅ PASSED** | Upload safely blocked with HTTP 400: Unsupported file extension '.sh'. Supported formats: .bmp, .jpeg, .jpg, .png, .tif, .tiff, .webp. |
| 10 | Forensic Markdown report generation and download | `200` | `200` | **✅ PASSED** | Served report attachment with length 3381 bytes. |