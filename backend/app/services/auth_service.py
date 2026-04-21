"""Authentication service."""
import re
from typing import Optional
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import verify_password, get_password_hash
from app.models.db.user import User
from app.models.db.workspace import Workspace
from app.models.schemas.user import UserCreate


def _slugify(text: str) -> str:
    """
    Convert text to URL-safe slug.
    
    Args:
        text: Text to slugify
        
    Returns:
        Slugified text
    """
    text = text.lower().strip()
    text = re.sub(r'[^\w\s-]', '', text)
    text = re.sub(r'[-\s]+', '-', text)
    return text


async def register_user(db: AsyncSession, user_create: UserCreate) -> User:
    """
    Register a new user with a workspace.
    
    Args:
        db: Database session
        user_create: User creation data
        
    Returns:
        Created user
        
    Raises:
        ValueError: If email or username already exists
    """
    result = await db.execute(
        select(User).where(User.email == user_create.email)
    )
    if result.scalar_one_or_none():
        raise ValueError("Email already registered")
    
    result = await db.execute(
        select(User).where(User.username == user_create.username)
    )
    if result.scalar_one_or_none():
        raise ValueError("Username already taken")
    
    workspace_slug = _slugify(user_create.workspace_name)
    result = await db.execute(
        select(Workspace).where(Workspace.slug == workspace_slug)
    )
    if result.scalar_one_or_none():
        raise ValueError("Workspace name already taken")
    
    workspace = Workspace(
        name=user_create.workspace_name,
        slug=workspace_slug,
        owner_id=None
    )
    db.add(workspace)
    await db.flush()
    
    workspace.owner_id = workspace.id
    
    user = User(
        email=user_create.email,
        username=user_create.username,
        hashed_password=get_password_hash(user_create.password),
        workspace_id=workspace.id,
        is_active=True,
        is_superuser=False
    )
    db.add(user)
    await db.flush()
    
    await db.refresh(user)
    return user


async def authenticate_user(
    db: AsyncSession,
    email: str,
    password: str
) -> Optional[User]:
    """
    Authenticate a user by email and password.
    
    Args:
        db: Database session
        email: User email
        password: User password
        
    Returns:
        User if authentication successful, None otherwise
    """
    result = await db.execute(
        select(User).where(User.email == email)
    )
    user = result.scalar_one_or_none()
    
    if not user:
        return None
    
    if not verify_password(password, user.hashed_password):
        return None
    
    return user


async def get_current_user_from_token(
    db: AsyncSession,
    user_id: UUID
) -> Optional[User]:
    """
    Get user by ID from token.
    
    Args:
        db: Database session
        user_id: User UUID
        
    Returns:
        User if found, None otherwise
    """
    result = await db.execute(
        select(User).where(User.id == user_id)
    )
    return result.scalar_one_or_none()
