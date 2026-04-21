"""Create memory_entries table with pgvector.

Revision ID: 003
Revises: 002
Create Date: 2026-04-18 16:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID, JSONB

# revision identifiers, used by Alembic.
revision: str = '003'
down_revision: Union[str, None] = '002'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create pgvector extension and memory_entries table."""
    op.execute('CREATE EXTENSION IF NOT EXISTS vector')
    
    op.create_table(
        'memory_entries',
        sa.Column('id', UUID(as_uuid=True), primary_key=True),
        sa.Column('workspace_id', UUID(as_uuid=True), nullable=False),
        sa.Column('run_id', UUID(as_uuid=True), nullable=True),
        sa.Column('content', sa.Text(), nullable=False),
        sa.Column('embedding', sa.String(), nullable=False),  # Will be vector(1536) in PostgreSQL
        sa.Column('metadata', JSONB, nullable=False, server_default='{}'),
        sa.Column('created_at', sa.DateTime(), nullable=False, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime(), nullable=False, server_default=sa.func.now(), onupdate=sa.func.now()),
        sa.ForeignKeyConstraint(['workspace_id'], ['workspaces.id'], ondelete='CASCADE'),
    )
    op.create_index('ix_memory_entries_id', 'memory_entries', ['id'])
    op.create_index('ix_memory_entries_workspace_id', 'memory_entries', ['workspace_id'])
    op.create_index('ix_memory_entries_run_id', 'memory_entries', ['run_id'])
    
    # Create HNSW index for vector similarity search
    op.execute(
        'CREATE INDEX memory_entries_embedding_idx ON memory_entries '
        'USING hnsw (embedding vector_cosine_ops)'
    )


def downgrade() -> None:
    """Drop memory_entries table and pgvector extension."""
    op.drop_index('memory_entries_embedding_idx', 'memory_entries')
    op.drop_index('ix_memory_entries_run_id', 'memory_entries')
    op.drop_index('ix_memory_entries_workspace_id', 'memory_entries')
    op.drop_index('ix_memory_entries_id', 'memory_entries')
    op.drop_table('memory_entries')
    
    op.execute('DROP EXTENSION IF EXISTS vector')
