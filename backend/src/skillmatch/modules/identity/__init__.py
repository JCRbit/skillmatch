"""Identity and access: authentication, roles and server-side authorisation.

Other modules resolve the contact of a user through :func:`find_contact` instead of importing the
model: the identity tables stay private to this module, and nothing but a name and an email ever
leaves it.
"""

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from skillmatch.modules.identity.models import User


@dataclass(frozen=True, slots=True)
class AccountContact:
    """The only account data another module may read: the email of the user."""

    email: str


async def find_contact(session: AsyncSession, user_id: int) -> AccountContact | None:
    """Return the contact of an account, or ``None`` when the user does not exist.

    It exists for the flows that release a contact between two parties (a mutual match): they need
    the email and nothing else, so no password hash, role or status leaves this module.
    """
    result = await session.execute(select(User.email).where(User.id == user_id))
    email = result.scalar_one_or_none()
    return None if email is None else AccountContact(email=email)


__all__ = ["AccountContact", "find_contact"]
