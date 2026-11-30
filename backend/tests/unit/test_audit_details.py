"""Details schemas: free of free text by construction, strict, and in step with what they mirror."""

import typing
from enum import Enum

import pytest
from pydantic import ValidationError

from skillmatch.modules.audit import (
    AuditAction,
    AuditDetails,
    AuditOutcome,
    AuditRead,
    AuthLoginFailed,
    ConsentPurposeRef,
    ConsentWithdrawn,
    DeletionFailureRef,
    DeletionKindRef,
    EvidenceReviewActionRef,
    EvidenceStatusRef,
    LoginFailure,
    PolicyVersionRef,
    ProfileCreated,
    ProjectionDenied,
    RegisteredRole,
    policy_version_ref,
)
from skillmatch.modules.candidates.models import ConsentPurpose, EvidenceStatus
from skillmatch.modules.candidates.schemas import EvidenceReviewRequest
from skillmatch.modules.candidates.service import DEFAULT_POLICY_VERSION
from skillmatch.modules.identity.models import UserRole
from skillmatch.modules.lifecycle import FailureCode, JobKind


def _all_details() -> list[type[AuditDetails]]:
    """Every concrete details model, found through the base class."""
    found: list[type[AuditDetails]] = []
    pending = list(AuditDetails.__subclasses__())
    while pending:
        model = pending.pop()
        found.append(model)
        pending.extend(model.__subclasses__())
    return found


# --------------------------------------------------------------------------- structure
def test_every_action_has_a_details_schema() -> None:
    assert {model.action for model in _all_details()} == set(AuditAction)


def test_no_details_field_can_hold_free_text() -> None:
    """Only enums, booleans and bounded integers: there is no ``str``, mapping or list field."""
    for model in _all_details():
        for name, field in model.model_fields.items():
            annotation = field.annotation
            allowed = annotation in {bool, int} or (
                isinstance(annotation, type) and issubclass(annotation, Enum)
            )
            assert allowed, f"{model.__name__}.{name} is {annotation!r}"


def test_details_reject_unknown_fields_and_untyped_values() -> None:
    with pytest.raises(ValidationError):
        ProfileCreated(email="ana@example.com")  # type: ignore[call-arg]
    with pytest.raises(ValidationError):
        AuthLoginFailed(reason="invalid_credentials")  # type: ignore[arg-type]
    with pytest.raises(ValidationError):
        AuditRead(result_count=-1)
    with pytest.raises(ValidationError):
        AuditRead(result_count=1001)


def test_details_serialise_to_plain_json_values() -> None:
    details = ConsentWithdrawn(
        purpose=ConsentPurposeRef.SKILLS, policy_version=PolicyVersionRef.V2026_11
    )

    assert details.model_dump(mode="json") == {"purpose": "skills", "policy_version": "2026-11"}


def test_non_success_events_declare_the_outcomes_they_accept() -> None:
    assert AuthLoginFailed.outcomes == frozenset({AuditOutcome.DENIED})
    assert ProjectionDenied.outcomes == frozenset({AuditOutcome.DENIED})
    assert ProfileCreated.outcomes == frozenset({AuditOutcome.SUCCESS})


# --------------------------------------------------------------------------- client input
def test_a_policy_version_the_client_sent_is_never_stored_verbatim() -> None:
    assert policy_version_ref("2026-11") is PolicyVersionRef.V2026_11
    assert policy_version_ref("2099-01") is PolicyVersionRef.OTHER
    hostile = policy_version_ref("ana.garcia@example.com")
    assert hostile is PolicyVersionRef.OTHER
    assert "ana" not in hostile.value


def test_the_default_policy_version_is_known_to_the_audit_trail() -> None:
    assert policy_version_ref(DEFAULT_POLICY_VERSION) is not PolicyVersionRef.OTHER


# --------------------------------------------------------------------------- mirrored vocabularies
def test_consent_purposes_mirror_the_candidates_module() -> None:
    assert {ref.value for ref in ConsentPurposeRef} == {item.value for item in ConsentPurpose}


def test_evidence_statuses_mirror_the_candidates_module() -> None:
    assert {ref.value for ref in EvidenceStatusRef} == {item.value for item in EvidenceStatus}


def test_evidence_review_actions_mirror_the_request_schema() -> None:
    literal = EvidenceReviewRequest.model_fields["action"].annotation
    assert {ref.value for ref in EvidenceReviewActionRef} == set(typing.get_args(literal))


def test_deletion_vocabularies_mirror_the_lifecycle_module() -> None:
    assert {ref.value for ref in DeletionKindRef} == {item.value for item in JobKind}
    assert {ref.value for ref in DeletionFailureRef} == {item.value for item in FailureCode}


def test_registrable_roles_are_account_roles_and_never_admin() -> None:
    values = {role.value for role in RegisteredRole}

    assert values <= {role.value for role in UserRole}
    assert UserRole.ADMIN.value not in values


def test_login_failure_reasons_are_closed() -> None:
    assert {reason.value for reason in LoginFailure} == {"invalid_credentials", "inactive_account"}
