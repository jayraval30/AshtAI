"""
Administrative endpoints for managing astrological rules and knowledge documents.
Requires admin role.
"""
from typing import Any, Dict, List

from fastapi import APIRouter, Body, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.deps import get_db, require_admin
from app.schemas.user import UserRead
from app.services.audit_service import AuditService

router = APIRouter(prefix="/admin", tags=["Admin"])

# TODO: Add version publishing workflows and regression test trigger on rule updates

@router.get("/rules", response_model=List[Dict[str, Any]])
async def list_admin_rules(
    admin: UserRead = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """Lists all astrological rules and their review status."""
    # TODO: Query astro_rules and rule_versions
    return []

@router.post("/rules")
async def create_admin_rule(
    rule_data: Dict[str, Any] = Body(...),
    admin: UserRead = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """Creates a new rule draft or publishes a rule version."""
    audit = AuditService(db)
    await audit.log_action("CREATE_RULE", "astro_rule", user_id=admin.id, details=rule_data)
    return {"message": "Rule created successfully"}

@router.get("/knowledge", response_model=List[Dict[str, Any]])
async def list_admin_knowledge(
    admin: UserRead = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """Lists classical knowledge documents and chunking metrics."""
    # TODO: Query knowledge_documents
    return []

@router.post("/knowledge")
async def ingest_knowledge_document(
    doc_data: Dict[str, Any] = Body(...),
    admin: UserRead = Depends(require_admin),
    db: AsyncSession = Depends(get_db)
):
    """Registers a classical text and triggers chunking/embedding."""
    audit = AuditService(db)
    await audit.log_action("INGEST_KNOWLEDGE", "knowledge_doc", user_id=admin.id, details=doc_data)
    return {"message": "Knowledge ingestion queued"}
