# Development record

- Built the rule model and original analytic scenery under a clean upstream clone.
- Physics pilot exposed an optimistic draft deadline: a real urgent scan occurred at 23.068 s on seed 9001. The 21 s placeholder was removed, and final 34 s selected within the gap from development-only seeds 9001–9003. Under deadline-off, urgent-first scanned red at 21.504–23.160 s; bulk-first at 87.400–88.848 s. The evaluation seeds 0–15 are disjoint.
- An implementation error initially used the event type parameter twice in the action logger; fixed and reran, retaining no claims from the failed attempt.
- Reference strategy uses manifest order and nominal shelf/receiving marks, not exact hidden dynamic object poses or contact labels. The model-facing API does not expose scene state, score internals, object poses, or a scripted solve.
- The original game was not played as part of this contribution. No trained or frontier model run, human acceptance, real-hardware transfer, public publication, or paper authorship is implied.
- AI assistance: design/implementation/tests/documentation/physics reproduction; human credit and hours must be provided by contributors themselves before a public submission. No human evaluation claimed.
