# Verification Principles

This document defines the core philosophy of the Document Intelligence Verification Framework. These principles are immutable and must be strictly adhered to in order to maintain the integrity of the framework.

1. **Never modify production code to satisfy verification.** The verification framework must adapt to the application. The application must never be modified (e.g., exposing internal state, adding fake endpoints, altering routing) merely to satisfy verification.

2. **Prefer Black-box verification.** Verify through public REST APIs exactly as a client would to ensure that what we test is what the user experiences.

3. **White-box verification exists only for integrity validation.** Direct database or internal system access is reserved solely for cross-verification (e.g., verifying database rows matched the API response) and should never replace primary verification.

4. **Every PASS must include runtime evidence.** A module reporting `PASS` must explicitly state its evidence (e.g., runtime log sample, API response snippet, database verification result, latency). An unsupported `PASS` is considered a failure.

5. **Every FAIL must include root cause, classification, and evidence.** Generic exceptions are insufficient. Failures must be classified (e.g., Configuration Error, Infrastructure Error, Application Bug) with contextual evidence.

6. **Never fabricate metrics.** Every metric reported must trace directly to an actual runtime observation or query. 

7. **Never silently skip failed checks.** If a check cannot be executed (e.g., missing dependencies or configuration), it must explicitly log a `SKIP` status along with a detailed reason.

8. **Every generated artifact must be verified after generation.** Do not assume that file creation succeeded. Check file existence and confirm non-zero file sizes.

9. **The Golden Dataset is immutable.** The dataset is permanently frozen and benchmarked via a checksum manifest (`manifest.json` and `checksums.json`). Any mutation requires an explicit regeneration workflow; tampered datasets must immediately throw a Configuration Error.

10. **Regression detection is more important than benchmark scores.** Stability is paramount. A system that passed yesterday but fails today is a `FAIL`, regardless of its absolute performance score.

11. **Verification must remain deterministic whenever possible.** If a subsystem (like an LLM) cannot guarantee deterministic generated text, verification should focus on routing decisions (e.g., Intent, Strategy, Tool, Prompt Template selection) instead of exact text matches.

12. **The verifier must adapt to the application—not vice versa.** If the application naturally evolves its architecture, the verifier must be updated to align. Do not enforce outdated verification schemas on new production code.
