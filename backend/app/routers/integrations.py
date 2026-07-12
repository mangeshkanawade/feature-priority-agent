from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user
from app.models import Integration, IntegrationProvider, RawRequest, SourceChannel, User, utcnow
from app.schemas import AdoConnectIn, IntegrationOut, JiraConnectIn, SyncResult
from app.security import decrypt_secret, encrypt_secret
from app.services import integrations as integrations_service

router = APIRouter(prefix="/api/integrations", tags=["integrations"])


@router.get("", response_model=list[IntegrationOut])
def list_integrations(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return db.query(Integration).filter(Integration.user_id == current_user.id).all()


@router.post("/jira/connect", response_model=IntegrationOut, status_code=201)
def connect_jira(payload: JiraConnectIn, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    try:
        integrations_service.test_jira_connection(payload.base_url, payload.email, payload.api_token)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    existing = (
        db.query(Integration)
        .filter(Integration.user_id == current_user.id, Integration.provider == IntegrationProvider.JIRA)
        .first()
    )
    if existing:
        db.delete(existing)
        db.flush()

    integration = Integration(
        user_id=current_user.id,
        provider=IntegrationProvider.JIRA,
        base_url=payload.base_url,
        account_email=payload.email,
        project_key=payload.project_key,
        encrypted_token=encrypt_secret(payload.api_token),
    )
    db.add(integration)
    db.commit()
    db.refresh(integration)
    return integration


@router.post("/ado/connect", response_model=IntegrationOut, status_code=201)
def connect_ado(payload: AdoConnectIn, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    try:
        integrations_service.test_ado_connection(payload.org_url, payload.project, payload.personal_access_token)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    existing = (
        db.query(Integration)
        .filter(Integration.user_id == current_user.id, Integration.provider == IntegrationProvider.AZURE_DEVOPS)
        .first()
    )
    if existing:
        db.delete(existing)
        db.flush()

    integration = Integration(
        user_id=current_user.id,
        provider=IntegrationProvider.AZURE_DEVOPS,
        base_url=payload.org_url,
        account_email=None,
        project_key=payload.project,
        encrypted_token=encrypt_secret(payload.personal_access_token),
    )
    db.add(integration)
    db.commit()
    db.refresh(integration)
    return integration


@router.post("/{integration_id}/sync", response_model=SyncResult)
def sync_integration(integration_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    integration = (
        db.query(Integration)
        .filter(Integration.id == integration_id, Integration.user_id == current_user.id)
        .first()
    )
    if not integration:
        raise HTTPException(status_code=404, detail="Integration not found")

    token = decrypt_secret(integration.encrypted_token)
    try:
        if integration.provider == IntegrationProvider.JIRA:
            items = integrations_service.fetch_jira_issues(
                integration.base_url, integration.account_email, token, integration.project_key
            )
            source = SourceChannel.JIRA
        else:
            items = integrations_service.fetch_ado_workitems(integration.base_url, integration.project_key, token)
            source = SourceChannel.AZURE_DEVOPS
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    existing_refs = {
        ref
        for (ref,) in db.query(RawRequest.external_ref).filter(RawRequest.external_ref.in_([i["external_ref"] for i in items]))
    }

    inserted = 0
    for item in items:
        if item["external_ref"] in existing_refs:
            continue
        db.add(
            RawRequest(
                source=source,
                raw_text=item["raw_text"],
                normalized_text=item["raw_text"],
                external_ref=item["external_ref"],
            )
        )
        inserted += 1

    integration.last_synced_at = utcnow()
    db.commit()

    return SyncResult(inserted=inserted, skipped_duplicates=len(items) - inserted)


@router.delete("/{integration_id}", status_code=204)
def disconnect_integration(integration_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    integration = (
        db.query(Integration)
        .filter(Integration.id == integration_id, Integration.user_id == current_user.id)
        .first()
    )
    if not integration:
        raise HTTPException(status_code=404, detail="Integration not found")
    db.delete(integration)
    db.commit()
