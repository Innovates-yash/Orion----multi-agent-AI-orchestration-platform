"""Audit logging for security and compliance."""
import csv
from datetime import datetime
from io import StringIO
from typing import Dict, Any, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.db.audit_log import AuditLog


class AuditLogger:
    """Logger for audit events."""
    
    @staticmethod
    async def log(
        db: AsyncSession,
        workspace_id: str,
        user_id: Optional[str],
        action: str,
        resource_type: str,
        resource_id: Optional[str],
        details: Dict[str, Any],
        ip_address: Optional[str] = None
    ) -> None:
        """
        Log an audit event.
        
        Args:
            db: Database session
            workspace_id: Workspace identifier
            user_id: User identifier (optional for system actions)
            action: Action performed
            resource_type: Type of resource
            resource_id: Resource identifier
            details: Additional details
            ip_address: Client IP address
        """
        audit_entry = AuditLog(
            workspace_id=workspace_id,
            user_id=user_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            details=details,
            ip_address=ip_address
        )
        
        db.add(audit_entry)
        await db.flush()
        
        print(f"[AuditLog] {action} on {resource_type}:{resource_id} by user {user_id}")
    
    @staticmethod
    async def export_csv(
        db: AsyncSession,
        workspace_id: str,
        start_date: datetime,
        end_date: datetime
    ) -> str:
        """
        Export audit logs as CSV.
        
        Args:
            db: Database session
            workspace_id: Workspace identifier
            start_date: Start date for export
            end_date: End date for export
            
        Returns:
            CSV string
        """
        result = await db.execute(
            select(AuditLog)
            .where(
                AuditLog.workspace_id == workspace_id,
                AuditLog.created_at >= start_date,
                AuditLog.created_at <= end_date
            )
            .order_by(AuditLog.created_at.desc())
        )
        logs = result.scalars().all()
        
        output = StringIO()
        writer = csv.writer(output)
        
        writer.writerow([
            "ID", "Timestamp", "User ID", "Action", "Resource Type",
            "Resource ID", "IP Address", "Details"
        ])
        
        for log in logs:
            writer.writerow([
                str(log.id),
                log.created_at.isoformat(),
                str(log.user_id) if log.user_id else "",
                log.action,
                log.resource_type,
                log.resource_id or "",
                log.ip_address or "",
                str(log.details)
            ])
        
        csv_content = output.getvalue()
        output.close()
        
        print(f"[AuditLog] Exported {len(logs)} entries for workspace {workspace_id}")
        
        return csv_content


audit_logger = AuditLogger()
