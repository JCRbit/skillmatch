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

from functools import lru_cache
from typing import Annotated

from fastapi import APIRouter, Depends, Response, status

from skillmatch.api.deps import CurrentUserDep, SessionDep, SettingsDep
from skillmatch.api.problems import problem_responses
from skillmatch.modules.identity.email import EmailDeliveryError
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
    LoginRequest,
    RegisterRequest,
    ResendVerificationRequest,
    ResetPasswordRequest,
    TokenResponse,
    UserRead,
    VerifyEmailRequest,
)
from skillmatch.modules.identity.service import AuthService

router = APIRouter(prefix="/auth", tags=["auth"])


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
async def register(body: RegisterRequest, service: AuthServiceDep, settings: SettingsDep, session: SessionDep) -> UserRead:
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
    return GenericMessageResponse(message="If the account exists, a verification email has been sent.")


@router.post(
    "/verify-email/confirm",
    summary="Confirm email verification",
    responses=problem_responses(400, 422, 429),
)
async def confirm_verify_email(body: VerifyEmailRequest, session: SessionDep) -> GenericMessageResponse:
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
            send_password_reset_email(settings=settings, to_email=user.email, raw_token=issued.raw)
            await session.commit()
        except Exception:
            await session.rollback()
    return GenericMessageResponse(message="If the account exists, a password reset email has been sent.")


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
    user = await confirm_password_reset(session, raw_token=body.token, new_password=body.new_password, hasher=hasher)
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
