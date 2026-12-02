"""Strict, per-action schemas for the ``details`` of an audit event (FR-018).

The rule that keeps the audit trail free of sensitive data is structural, not a filter: a details
model can only hold enums, booleans and small bounded integers. There is no ``str`` field and no
free-form mapping, so nothing a client typed (an email, a name, a note, a URL, a token) can be
copied into an event, whatever it looks like. A value is never "safe because it matches a regular
expression": it is either a member of a closed vocabulary or it is not stored.

The vocabularies below are owned by this module so that it depends on no other module; tests in
the modules that produce the events check that each vocabulary matches the source it mirrors.
"""

from enum import StrEnum
from typing import Annotated, ClassVar

from pydantic import BaseModel, ConfigDict, Field

from skillmatch.modules.audit.models import AuditAction, AuditOutcome, AuditResourceType

BoundedCount = Annotated[int, Field(ge=0, le=1000)]
"""A small count (for example, how many rows a page returned)."""

BoundedId = Annotated[int, Field(ge=1, le=2_147_483_647)]
"""An internal identifier of a business resource (a vacancy), never a person's identifier."""


class RegisteredRole(StrEnum):
    """Roles that public registration can create."""

    TALENTO = "talento"
    EMPRESA = "empresa"


class LoginFailure(StrEnum):
    """Why a login was refused. The client never sees this distinction; administrators do."""

    INVALID_CREDENTIALS = "invalid_credentials"
    INACTIVE_ACCOUNT = "inactive_account"


class ConsentPurposeRef(StrEnum):
    """Mirror of ``ConsentPurpose`` in the candidates module."""

    DISCOVERY = "discovery"
    LOCATION = "location"
    SKILLS = "skills"


class ContactReleasePurposeRef(StrEnum):
    """The specific authorization that allowed a contact release."""

    MATCH_CONTACT = "match_contact"


class PolicyVersionRef(StrEnum):
    """Consent policy versions known to the audit trail; anything else is stored as ``OTHER``."""

    V2026_11 = "2026-11"
    OTHER = "other"


class EvidenceReviewActionRef(StrEnum):
    """Mirror of the review actions of an evidence."""

    CONFIRM = "confirm"
    CORRECT = "correct"
    WITHDRAW = "withdraw"


class EvidenceStatusRef(StrEnum):
    """Mirror of ``EvidenceStatus`` in the candidates module."""

    PROPOSED = "proposed"
    CONFIRMED = "confirmed"
    CORRECTED = "corrected"
    WITHDRAWN = "withdrawn"


class ProjectionDenialReason(StrEnum):
    """Why a request for a pseudonymised profile was refused."""

    NOT_SHARED = "not_shared"


class DeletionKindRef(StrEnum):
    """Mirror of the kinds of deletion job."""

    PROFILE_ERASURE = "profile_erasure"
    CONSENT_WITHDRAWAL = "consent_withdrawal"


class DeletionFailureRef(StrEnum):
    """Mirror of the failure codes of a deletion job."""

    ADAPTER_ERROR = "adapter_error"
    VERIFICATION_FAILED = "verification_failed"
    UNEXPECTED = "unexpected"


_KNOWN_POLICY_VERSIONS = frozenset(
    version.value for version in PolicyVersionRef if version is not PolicyVersionRef.OTHER
)


def policy_version_ref(raw: str) -> PolicyVersionRef:
    """Map the policy version a client declared to a known version, or ``OTHER``.

    The raw string is client input: it is looked up in an allowlist and never stored itself.
    """
    if raw in _KNOWN_POLICY_VERSIONS:
        return PolicyVersionRef(raw)
    return PolicyVersionRef.OTHER


class AuditDetails(BaseModel):
    """Base of every details schema.

    Subclasses declare which action and resource type they describe and, when it is not a
    success, which outcomes they accept. The recorder rejects any other combination.
    """

    model_config = ConfigDict(extra="forbid", frozen=True, strict=True)

    action: ClassVar[AuditAction]
    resource_type: ClassVar[AuditResourceType]
    outcomes: ClassVar[frozenset[AuditOutcome]] = frozenset({AuditOutcome.SUCCESS})


# --------------------------------------------------------------------------- authentication
class AuthRegistered(AuditDetails):
    """A public account was created."""

    action = AuditAction.AUTH_REGISTERED
    resource_type = AuditResourceType.USER
    registered_role: RegisteredRole


class AuthLogin(AuditDetails):
    """A login succeeded."""

    action = AuditAction.AUTH_LOGIN
    resource_type = AuditResourceType.USER


class AuthLoginFailed(AuditDetails):
    """A login was refused. The email the client typed is deliberately not recorded."""

    action = AuditAction.AUTH_LOGIN_FAILED
    resource_type = AuditResourceType.USER
    outcomes = frozenset({AuditOutcome.DENIED})
    reason: LoginFailure


# --------------------------------------------------------------------------- candidates
class ProfileCreated(AuditDetails):
    """A candidate profile was created."""

    action = AuditAction.PROFILE_CREATED
    resource_type = AuditResourceType.CANDIDATE_PROFILE


class ProfileDeleted(AuditDetails):
    """A candidate profile and its dependent data were deleted."""

    action = AuditAction.PROFILE_DELETED
    resource_type = AuditResourceType.CANDIDATE_PROFILE


class VisibilityChanged(AuditDetails):
    """The visibility flags of a profile were set."""

    action = AuditAction.VISIBILITY_CHANGED
    resource_type = AuditResourceType.CANDIDATE_PROFILE
    discoverable: bool
    show_location: bool


class ConsentGranted(AuditDetails):
    """A consent was granted. The consent belongs to the profile, which is the resource."""

    action = AuditAction.CONSENT_GRANTED
    resource_type = AuditResourceType.CANDIDATE_PROFILE
    purpose: ConsentPurposeRef
    policy_version: PolicyVersionRef


class ConsentWithdrawn(AuditDetails):
    """A consent was withdrawn."""

    action = AuditAction.CONSENT_WITHDRAWN
    resource_type = AuditResourceType.CANDIDATE_PROFILE
    purpose: ConsentPurposeRef
    policy_version: PolicyVersionRef


class ProjectDeleted(AuditDetails):
    """A project and its evidences were deleted."""

    action = AuditAction.PROJECT_DELETED
    resource_type = AuditResourceType.PROJECT


class EvidenceReviewed(AuditDetails):
    """The candidate reviewed an evidence. The note and any corrected text are not recorded."""

    action = AuditAction.EVIDENCE_REVIEWED
    resource_type = AuditResourceType.EVIDENCE
    review_action: EvidenceReviewActionRef
    from_status: EvidenceStatusRef
    to_status: EvidenceStatusRef


class ProjectionViewed(AuditDetails):
    """A company read the pseudonymised projection of a candidate."""

    action = AuditAction.PROJECTION_VIEWED
    resource_type = AuditResourceType.CANDIDATE_PROFILE


class ProjectionDenied(AuditDetails):
    """A company asked for a projection that is not shared (or does not exist)."""

    action = AuditAction.PROJECTION_VIEWED
    resource_type = AuditResourceType.CANDIDATE_PROFILE
    outcomes = frozenset({AuditOutcome.DENIED})
    reason: ProjectionDenialReason


# --------------------------------------------------------------------------- interactions
class InterestExpressed(AuditDetails):
    """A party expressed interest. The vacancy is a business resource, not personal data."""

    action = AuditAction.INTEREST_EXPRESSED
    resource_type = AuditResourceType.INTEREST
    vacancy_id: BoundedId


class InterestWithdrawn(AuditDetails):
    """A party withdrew an interest. The contact of the match stops being served at once."""

    action = AuditAction.INTEREST_WITHDRAWN
    resource_type = AuditResourceType.INTEREST
    vacancy_id: BoundedId


class MatchCreated(AuditDetails):
    """Two active interests produced a match. Recorded once per match."""

    action = AuditAction.MATCH_CREATED
    resource_type = AuditResourceType.MATCH
    vacancy_id: BoundedId


class MatchClosed(AuditDetails):
    """A match was closed because one of its interests was withdrawn."""

    action = AuditAction.MATCH_CLOSED
    resource_type = AuditResourceType.MATCH
    vacancy_id: BoundedId


class ContactReleased(AuditDetails):
    """The candidate authorized contact sharing for a specific mutual match."""

    action = AuditAction.CONTACT_RELEASED
    resource_type = AuditResourceType.MATCH
    purpose: ContactReleasePurposeRef


# --------------------------------------------------------------------------- companies and jobs
class CompanyCreated(AuditDetails):
    """A company profile was created."""

    action = AuditAction.COMPANY_CREATED
    resource_type = AuditResourceType.COMPANY


class CompanyUpdated(AuditDetails):
    """A company profile was updated."""

    action = AuditAction.COMPANY_UPDATED
    resource_type = AuditResourceType.COMPANY


class CompanyDeleted(AuditDetails):
    """A company profile was deleted."""

    action = AuditAction.COMPANY_DELETED
    resource_type = AuditResourceType.COMPANY


class VacancyCreated(AuditDetails):
    """A vacancy was created."""

    action = AuditAction.VACANCY_CREATED
    resource_type = AuditResourceType.VACANCY


class VacancyUpdated(AuditDetails):
    """A vacancy was updated."""

    action = AuditAction.VACANCY_UPDATED
    resource_type = AuditResourceType.VACANCY


class VacancyDeleted(AuditDetails):
    """A vacancy was deleted."""

    action = AuditAction.VACANCY_DELETED
    resource_type = AuditResourceType.VACANCY


# --------------------------------------------------------------------------- audit and lifecycle
class AuditRead(AuditDetails):
    """An administrator read a page of the audit trail."""

    action = AuditAction.AUDIT_READ
    resource_type = AuditResourceType.AUDIT_LOG
    result_count: BoundedCount


class DeletionCompleted(AuditDetails):
    """Every destination confirmed a deletion job."""

    action = AuditAction.DELETION_COMPLETED
    resource_type = AuditResourceType.DELETION_JOB
    kind: DeletionKindRef
    targets_confirmed: BoundedCount


class DeletionFailed(AuditDetails):
    """A deletion job ran out of attempts without every destination confirming."""

    action = AuditAction.DELETION_FAILED
    resource_type = AuditResourceType.DELETION_JOB
    outcomes = frozenset({AuditOutcome.FAILED})
    kind: DeletionKindRef
    failure: DeletionFailureRef


class DeletionRetried(AuditDetails):
    """An administrator put a dead deletion job back in the queue."""

    action = AuditAction.DELETION_RETRIED
    resource_type = AuditResourceType.DELETION_JOB
    kind: DeletionKindRef
