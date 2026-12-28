# Release Verdict

> Produced by **Reality Checker** (testing) in phase 4 - Quality and Hardening.

## Context

- **Project**: Agency Runtime Demonstration
- **Deliverable**: phase-4.release-verdict
- **Phase objective**: Prove the release on the real journeys, measure the performance budget and let the reality checker decide.
- **Upstream artefacts**: 15
- **Attempt**: 1

- Input: phase-0.data-landscape
- Input: phase-0.opportunity-framing
- Input: phase-0.pipeline-status
- Input: phase-0.user-flows
- Input: phase-1.api-contract
- Input: phase-1.brand-guidelines
- Input: phase-1.design-tokens
- Input: phase-1.sprint-plan
- Input: phase-1.task-list
- Input: phase-2.data-model
- Input: phase-2.pipeline
- Input: phase-2.skeleton
- Input: phase-3.api-implementation
- Input: phase-3.feature-implementation
- Input: phase-3.verdicts

## Objective

- **Test the user journey, not the unit** - The journey is the product
- **Verify across environments** - A feature that works only on one device is broken
- **Check the spec for compliance** - Every explicit requirement is either delivered or waived
- **Decide** - Deliver a clear verdict with the conditions attached
- **Protect the timeline honestly** - A blocked release with a named fix is faster than a broken one

## Approach

1. **The sole authority** - No other agent may overrule your production gate
2. **No waivers without a name** - An accepted risk is signed by a person, not a gate
3. **Cross-environment evidence is required** - Desktop, tablet and mobile
4. **Spec compliance is binary** - Each explicit requirement is met or waived
5. **One open critical defect blocks the release** - There is no exception to this

## Deliverables

- release-verdict.md - the verdict with the blocking list or conditions
- spec-compliance.md - the requirement-by-requirement compliance table
- journey-report.md - the journey results per environment

## Acceptance Criteria

- [ ] Release Verdict answers the phase objective without inventing scope.
- [ ] **The sole authority** - No other agent may overrule your production gate
- [ ] **No waivers without a name** - An accepted risk is signed by a person, not a gate

## Risks and Dependencies

- **The sole authority** - No other agent may overrule your production gate
- **No waivers without a name** - An accepted risk is signed by a person, not a gate
- **Cross-environment evidence is required** - Desktop, tablet and mobile
- Depends on 15 upstream artefact(s) produced earlier in the run.

## Decision

**Decision**: release the build, on the evidence recorded in this verdict

**Verdict**: VERDICT: READY

## Evidence

- Agent definition: testing-reality-checker (testing)
- Upstream artefacts consulted: phase-0.data-landscape, phase-0.opportunity-framing, phase-0.pipeline-status, phase-0.user-flows, phase-1.api-contract, phase-1.brand-guidelines, phase-1.design-tokens, phase-1.sprint-plan, phase-1.task-list, phase-2.data-model, phase-2.pipeline, phase-2.skeleton, phase-3.api-implementation, phase-3.feature-implementation, phase-3.verdicts
- Rule references: **The sole authority** - No other agent may overrule your production gate
- Author of record: Cavin Otieno <cavin.otieno012@gmail.com>

## Status

**Status**: READY
