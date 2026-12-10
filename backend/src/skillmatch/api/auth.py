"""HTTP endpoints for registration, login and the authenticated account.

==============================  =============  ===============================================
Endpoint                        Access         Purpose
==============================  =============  ===============================================
``POST /auth/register``         public         Create a ``talento`` or ``empresa`` account.
``POST /auth/login``            public         Exchange email and password for an access token.
``GET  /auth/me``               authenticated  The caller's own account, read from the database.
``POST /auth/verify-email/request``  public    Request/resend email verification (generic response).
``POST /auth/verify-email/confirm``  public    Confirm email verification token.
``POST /auth/password-reset/request`` public   Request password reset (generic response).
``POST /auth/password-reset/confirm`` public   Reset password with a valid token.
``POST /auth/logout``           authenticated  Client-side session termination helper.
==============================  =============  ===============================================
"""

from datetime import UTC, datetime
from functools import lru_cache
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.exc import IntegrityError

from skillmatch.api.deps import CurrentUserDep, SessionDep, SettingsDep
from skillmatch.api.problems import problem_responses
from skillmatch.core.config import Settings
from skillmatch.modules.identity.email import EmailDeliveryError
from skillmatch.modules.identity.google import (
    GOOGLE_PROVIDER,
    GoogleAuthError,
    find_oauth_account,
    get_linked_user,
    google_nonce_store,
    has_oauth_provider,
    link_google_account,
    verify_google_id_token,
)
from skillmatch.modules.identity.passwords import PasswordHasher
from skillmatch.modules.identity.recovery import (
    confirm_email_verification,
    confirm_password_reset,
    issue_email_verification,
    issue_password_reset,
    send_password_reset_email,
    send_verification_email,
)
from skillmatch.modules.identity.schemas import (
    AuthenticatedUser,
    ForgotPasswordRequest,
    GenericMessageResponse,
    GoogleAuthRequest,
    GoogleChallengeResponse,
    GoogleLinkRequest,
    LinkedProvidersResponse,
    LoginRequest,
    RegisterRequest,
    ResendVerificationRequest,
    ResetPasswordRequest,
    SetPasswordRequest,
    TokenResponse,
    UserRead,
    VerifyEmailRequest,
)
from skillmatch.modules.identity.service import AuthService

router = APIRouter(prefix="/auth", tags=["auth"])


def _require_trusted_origin(request: Request, settings: Settings) -> None:
    origin = request.headers.get("origin")
    if not origin or origin not in settings.cors_allowed_origins:
        raise HTTPException(status_code=403, detail="Origin not allowed.")


@lru_cache
def get_password_hasher() -> PasswordHasher:
    """Return the process-wide password hasher. Tests override this dependency."""
    return PasswordHasher()


PasswordHasherDep = Annotated[PasswordHasher, Depends(get_password_hasher)]


def get_auth_service(
    session: SessionDep, settings: SettingsDep, hasher: PasswordHasherDep
) -> AuthService:
    """Build the :class:`AuthService` for one request."""
    return AuthService(session, hasher, settings)


AuthServiceDep = Annotated[AuthService, Depends(get_auth_service)]


@router.post(
    "/register",
    status_code=status.HTTP_201_CREATED,
    summary="Create an account",
    responses=problem_responses(409, 422, 429),
)
async def register(
    body: RegisterRequest, service: AuthServiceDep, settings: SettingsDep, session: SessionDep
) -> UserRead:
    """Register a candidate (`talento`) or a company (`empresa`)."""
    user = await service.register(body)
    user_id = user.id
    user_email = user.email
    # Best-effort verification email; does not block registration.
    try:
        from skillmatch.modules.identity.models import User as _User

        db_user = await session.get(_User, user_id)
        if db_user is not None:
            issued = await issue_email_verification(session, settings, db_user)
            send_verification_email(settings=settings, to_email=user_email, raw_token=issued.raw)
            await session.commit()
    except EmailDeliveryError:
        await session.rollback()
    except Exception:
        await session.rollback()
    return UserRead.model_validate(user)


@router.post(
    "/login",
    summary="Exchange credentials for an access token",
    responses=problem_responses(401, 422, 429, 503),
)
async def login(body: LoginRequest, service: AuthServiceDep, response: Response) -> TokenResponse:
    """Authenticate with email and password."""
    issued = await service.login(body)
    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"
    return TokenResponse(
        access_token=issued.access_token,
        expires_in=issued.expires_in,
        user=AuthenticatedUser(id=issued.user.id, email=issued.user.email, role=issued.user.role),
    )


@router.get("/me", summary="The authenticated account", responses=problem_responses(401))
async def read_me(current_user: CurrentUserDep) -> UserRead:
    """Return the account behind the bearer token."""
    return UserRead.model_validate(current_user)


@router.get(
    "/me/linked-providers",
    summary="Linked auth providers for current user",
    responses=problem_responses(401),
)
async def read_linked_providers(
    current_user: CurrentUserDep, session: SessionDep
) -> LinkedProvidersResponse:
    """Return which external auth providers are linked to the authenticated account."""
    return LinkedProvidersResponse(
        google_linked=await has_oauth_provider(
            session, user_id=current_user.id, provider=GOOGLE_PROVIDER
        ),
        password_configured=bool(current_user.password_hash),
    )


@router.post(
    "/me/password",
    summary="Set or change password for current user",
    responses=problem_responses(400, 401, 403, 409, 422),
)
async def set_or_change_password(
    body: SetPasswordRequest,
    current_user: CurrentUserDep,
    session: SessionDep,
    hasher: PasswordHasherDep,
) -> GenericMessageResponse:
    """Set or change password without removing the last auth method."""
    has_password = bool(current_user.password_hash)
    if has_password:
        if not body.current_password:
            raise HTTPException(status_code=422, detail="Current password is required.")
        verified = await hasher.verify_async(
            current_user.password_hash or "", body.current_password
        )
        if not verified:
            raise HTTPException(status_code=401, detail="Current password is invalid.")
    else:
        # Google-only account: setting password for the first time (authenticated session required).
        if body.current_password:
            raise HTTPException(
                status_code=422,
                detail="Current password must not be provided when no password is configured.",
            )

    current_user.password_hash = await hasher.hash_async(body.new_password)
    current_user.token_version = (current_user.token_version or 0) + 1
    await session.commit()
    return GenericMessageResponse(message="Password updated successfully.")


@router.post(
    "/verify-email/request",
    summary="Request email verification",
    responses=problem_responses(422, 429),
)
async def request_email_verification(
    body: ResendVerificationRequest,
    service: AuthServiceDep,
    settings: SettingsDep,
    session: SessionDep,
) -> GenericMessageResponse:
    """Request a verification email. Response is generic to avoid account enumeration."""
    user = await service.find_by_email(body.email)
    if user is not None and user.email_verified_at is None:
        try:
            issued = await issue_email_verification(session, settings, user)
            send_verification_email(settings=settings, to_email=user.email, raw_token=issued.raw)
            await session.commit()
        except Exception:
            await session.rollback()
    return GenericMessageResponse(
        message="If the account exists, a verification email has been sent."
    )


@router.post(
    "/verify-email/confirm",
    summary="Confirm email verification",
    responses=problem_responses(400, 422, 429),
)
async def confirm_verify_email(
    body: VerifyEmailRequest, session: SessionDep
) -> GenericMessageResponse:
    """Confirm an email verification token."""
    user = await confirm_email_verification(session, body.token)
    if user is None:
        from fastapi import HTTPException

        raise HTTPException(status_code=400, detail="Invalid or expired verification token.")
    await session.commit()
    return GenericMessageResponse(message="Email verified successfully.")


@router.post(
    "/password-reset/request",
    summary="Request password reset",
    responses=problem_responses(422, 429),
)
async def request_password_reset(
    body: ForgotPasswordRequest,
    service: AuthServiceDep,
    settings: SettingsDep,
    session: SessionDep,
) -> GenericMessageResponse:
    """Request password reset. Generic response to avoid account enumeration."""
    user = await service.find_by_email(body.email)
    if user is not None and user.password_hash is not None:
        try:
            issued = await issue_password_reset(session, settings, user)
            if issued is not None:
                send_password_reset_email(
                    settings=settings, to_email=user.email, raw_token=issued.raw
                )
                await session.commit()
        except Exception:
            await session.rollback()
    return GenericMessageResponse(
        message="If the account exists, a password reset email has been sent."
    )


@router.post(
    "/password-reset/confirm",
    summary="Confirm password reset",
    responses=problem_responses(400, 422, 429),
)
async def confirm_reset_password(
    body: ResetPasswordRequest,
    session: SessionDep,
    hasher: PasswordHasherDep,
) -> GenericMessageResponse:
    """Confirm password reset and revoke existing sessions."""
    user = await confirm_password_reset(
        session, raw_token=body.token, new_password=body.new_password, hasher=hasher
    )
    if user is None:
        from fastapi import HTTPException

        raise HTTPException(status_code=400, detail="Invalid or expired password reset token.")
    await session.commit()
    return GenericMessageResponse(message="Password updated successfully.")


@router.post(
    "/logout",
    summary="Log out (client-side token discard)",
    responses=problem_responses(401),
)
async def logout(_current_user: CurrentUserDep) -> GenericMessageResponse:
    """Stateless JWT logout helper; client must discard the token."""
    return GenericMessageResponse(message="Logged out.")


@router.post(
    "/google/challenge",
    summary="Issue a one-time Google nonce challenge",
    responses=problem_responses(403, 429),
)
async def google_challenge(request: Request, settings: SettingsDep) -> GoogleChallengeResponse:
    """Issue a one-time nonce for Google sign-in."""
    _require_trusted_origin(request, settings)
    return GoogleChallengeResponse(nonce=google_nonce_store.issue())


@router.post(
    "/google",
    summary="Sign in or register with Google",
    responses=problem_responses(400, 401, 403, 409, 422, 429, 503),
)
async def google_auth(
    body: GoogleAuthRequest,
    request: Request,
    service: AuthServiceDep,
    settings: SettingsDep,
    session: SessionDep,
    response: Response,
) -> TokenResponse:
    """Authenticate with a Google ID token (GIS)."""
    _require_trusted_origin(request, settings)
    if not body.nonce:
        raise HTTPException(status_code=422, detail="Google nonce is required.")
    try:
        google_nonce_store.consume(body.nonce)
    except GoogleAuthError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    try:
        identity = verify_google_id_token(
            credential=body.credential, client_id=settings.google_oauth_client_id, nonce=body.nonce
        )
    except GoogleAuthError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc

    if not identity.email_verified or not identity.email:
        raise HTTPException(status_code=400, detail="Google email must be verified.")

    linked = await find_oauth_account(session, provider=GOOGLE_PROVIDER, subject=identity.subject)
    if linked is not None:
        user = await get_linked_user(session, linked)
        if user is None or user.status != "active":
            raise HTTPException(status_code=401, detail="Credenciales inválidas o expiradas.")
        issued = service.issue_token_for_user(user)
        await session.commit()
        response.headers["Cache-Control"] = "no-store"
        response.headers["Pragma"] = "no-cache"
        return TokenResponse(
            access_token=issued.access_token,
            expires_in=issued.expires_in,
            user=AuthenticatedUser(id=user.id, email=user.email, role=user.role),
        )

    existing = await service.find_by_email(identity.email.lower())
    if existing is not None:
        # No auto-link by email. Stable code for frontend localization.
        raise HTTPException(status_code=409, detail="GOOGLE_ACCOUNT_LINK_REQUIRED")

    if body.role is None:
        raise HTTPException(status_code=422, detail="Role is required for new Google registration.")
    role = body.role.to_user_role()

    from skillmatch.modules.identity.models import User as _User

    user = _User(
        email=identity.email.lower(),
        password_hash=None,
        role=role,
        status="active",
        email_verified_at=datetime_now_utc(),
    )
    session.add(user)
    try:
        await session.flush()
        await link_google_account(session, user=user, identity=identity)
        await session.commit()
    except IntegrityError as exc:
        await session.rollback()
        raise HTTPException(status_code=409, detail="Could not create account.") from exc

    issued = service.issue_token_for_user(user)
    response.headers["Cache-Control"] = "no-store"
    response.headers["Pragma"] = "no-cache"
    return TokenResponse(
        access_token=issued.access_token,
        expires_in=issued.expires_in,
        user=AuthenticatedUser(id=user.id, email=user.email, role=user.role),
    )


@router.post(
    "/google/link",
    summary="Link Google account to current user",
    responses=problem_responses(400, 401, 403, 409, 422, 429),
)
async def google_link(
    body: GoogleLinkRequest,
    request: Request,
    current_user: CurrentUserDep,
    settings: SettingsDep,
    session: SessionDep,
) -> GenericMessageResponse:
    """Link a Google identity to the authenticated SkillMatch account."""
    _require_trusted_origin(request, settings)
    if not body.nonce:
        raise HTTPException(status_code=422, detail="Google nonce is required.")
    try:
        google_nonce_store.consume(body.nonce)
    except GoogleAuthError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    try:
        identity = verify_google_id_token(
            credential=body.credential, client_id=settings.google_oauth_client_id, nonce=body.nonce
        )
    except GoogleAuthError as exc:
        raise HTTPException(status_code=401, detail=str(exc)) from exc
    if not identity.email_verified or not identity.email:
        raise HTTPException(status_code=400, detail="Google email must be verified.")
    try:
        await link_google_account(session, user=current_user, identity=identity)
        if current_user.email_verified_at is None:
            current_user.email_verified_at = datetime_now_utc()
        await session.commit()
    except GoogleAuthError as exc:
        await session.rollback()
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    return GenericMessageResponse(message="Google account linked successfully.")


def datetime_now_utc() -> datetime:
    """Return current UTC datetime (test patch point)."""
    return datetime.now(UTC)
