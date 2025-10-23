<!--
  ============================================================================
  SYNC IMPACT REPORT
  ============================================================================
  Version Change: (none) → 1.0.0

  Modified Principles: (Initial creation)

  Added Sections:
    - Core Principles (5 principles)
    - Development Standards
    - Quality & Testing
    - Governance

  Removed Sections: (none)

  Templates Status:
    ✅ plan-template.md - Constitution Check section aligned
    ✅ spec-template.md - User scenarios and requirements structure aligned
    ✅ tasks-template.md - Task organization by user story aligned
    ✅ checklist-template.md - Reviewed, no changes needed
    ✅ agent-file-template.md - Reviewed, no changes needed

  Follow-up TODOs:
    - None - all placeholders filled with initial values
  ============================================================================
-->

# MCP2Skill Constitution

## Core Principles

### I. Specification-First Development

Every feature MUST begin with a clear, documented specification before any implementation. Specifications MUST include:
- User scenarios with prioritized user stories (P1, P2, P3...)
- Functional requirements with unique identifiers (FR-001, FR-002...)
- Measurable success criteria (SC-001, SC-002...)
- Edge cases and error scenarios

**Rationale**: Specification-first development ensures alignment between stakeholders, reduces rework, and provides a clear contract for implementation and testing. User story prioritization enables incremental delivery and independent testing of MVP features.

### II. Independent User Story Implementation

Each user story MUST be independently implementable, testable, and deployable. User stories MUST:
- Deliver standalone value when implemented alone
- Have clear priority levels (P1 for critical, P2/P3 for enhancements)
- Include acceptance scenarios in Given-When-Then format
- Define how they can be tested independently

**Rationale**: Independent user stories enable incremental development, parallel work by multiple developers, and the ability to deliver an MVP based on any single high-priority story. This reduces risk and accelerates time-to-value.

### III. Constitution-Compliant Planning

All implementation plans MUST pass a Constitution Check before development begins. The check MUST verify:
- Adherence to specification-first principles
- User story independence and prioritization
- Appropriate technical context documentation
- Complexity justification for any violations

**Rationale**: Early validation against constitutional principles prevents architectural drift and ensures that design decisions align with project values. Any exceptions must be explicitly justified with reasoning about why simpler alternatives are insufficient.

### IV. Phase-Based Task Organization

Implementation tasks MUST be organized into clear phases:
- **Phase 1: Setup** - Project initialization and structure
- **Phase 2: Foundational** - Blocking prerequisites that MUST complete before any user story work
- **Phase 3+: User Stories** - One phase per user story, ordered by priority
- **Final Phase: Polish** - Cross-cutting improvements

**Rationale**: Phase-based organization makes dependencies explicit, enables parallel execution where possible, and provides clear checkpoints for validation. The foundational phase prevents wasted effort on user stories that lack necessary infrastructure.

### V. Testability & Validation

Each user story MUST define clear acceptance criteria and independent test procedures. Testing requirements MUST:
- Specify how the story can be validated in isolation
- Include realistic user scenarios, not just happy paths
- Define edge cases and error conditions
- Enable verification at story completion checkpoints

**Rationale**: Independent testability ensures that each story delivers real value and can be validated without requiring other stories. This enables incremental delivery and reduces integration risk.

## Development Standards

### Technical Context Requirements

All implementation plans MUST document:
- Language/version and primary dependencies (or "NEEDS CLARIFICATION")
- Storage approach if data persistence required
- Testing framework and approach
- Target platform and deployment context
- Performance goals and constraints specific to the domain
- Scale/scope expectations

**Rationale**: Explicit technical context prevents assumptions, enables informed design decisions, and provides a baseline for evaluating complexity justifications.

### Clarity Over Assumptions

When requirements are unclear or ambiguous, documentation MUST explicitly mark them with "NEEDS CLARIFICATION" followed by specific questions. Assumptions MUST NOT be made silently.

**Rationale**: Explicit identification of unclear requirements surfaces problems early, prevents wasted implementation effort, and creates opportunities for stakeholder input before commitment.

## Quality & Testing

### Test Organization (When Tests Required)

When testing is explicitly requested in specifications:
- Tests MUST be organized by user story (e.g., [US1], [US2])
- Contract tests MUST validate API/interface contracts
- Integration tests MUST validate user journeys end-to-end
- Tests MUST be written and FAIL before implementation begins

**Rationale**: Story-aligned test organization maintains traceability between requirements and validation. Test-first development ensures that tests actually validate implementation rather than being written to match existing code.

### Checkpoint Validation

Each user story phase MUST include a checkpoint defining:
- What should be functional at this point
- How to validate the story independently
- Expected deliverable value

**Rationale**: Checkpoints enable early detection of issues, provide natural demo points, and prevent accumulation of untested code.

## Governance

### Amendment Process

1. Proposed changes MUST identify affected principles and version bump type (MAJOR/MINOR/PATCH)
2. Impact analysis MUST review all template files for consistency
3. Version number MUST increment per semantic versioning:
   - **MAJOR**: Backward incompatible governance changes or principle removals
   - **MINOR**: New principles or materially expanded guidance
   - **PATCH**: Clarifications, wording fixes, non-semantic refinements
4. Sync Impact Report MUST document changes and template updates

### Compliance Verification

- All specifications and plans MUST pass Constitution Check
- Templates MUST remain aligned with constitutional principles
- Complexity violations MUST be justified with documented reasoning
- Template consistency MUST be maintained across amendments

### Development Guidance

For runtime development guidance and agent-specific instructions, refer to:
- `.claude/commands/*.md` for command-specific workflows
- `.specify/templates/*.md` for structural templates
- This constitution for non-negotiable principles and governance

**Version**: 1.0.0 | **Ratified**: 2025-10-23 | **Last Amended**: 2025-10-23
