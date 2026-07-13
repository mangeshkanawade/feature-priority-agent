from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.models import AccountTier, SourceChannel, Status


class CustomerOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    account_tier: str
    annual_contract_value: float


class RawRequestOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    source: str
    raw_text: str
    normalized_text: str | None
    customer_id: int | None
    feature_id: int | None
    created_at: datetime


class FeatureOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    category: str | None
    business_goal: str | None
    customer_intent: str | None
    complexity: str | None
    complexity_reasoning: str | None
    status: str
    delivered_at: datetime | None
    business_impact_score: float | None
    business_impact_reasoning: str | None
    sentiment_score: float | None
    request_count: int
    enterprise_customer_count: int
    total_annual_contract_value: float
    priority_score: float | None
    score_breakdown: dict | None
    recommendation: str | None
    created_at: datetime
    source_channels: list[str] = []


class FeatureDetailOut(FeatureOut):
    raw_requests: list[RawRequestOut]


class FeatureStatusUpdate(BaseModel):
    status: Status


class ManualRequestIn(BaseModel):
    source: SourceChannel | None = None
    raw_text: str = Field(min_length=1)
    customer_name: str | None = None
    account_tier: AccountTier | None = None
    annual_contract_value: float | None = None


class BulkPasteIn(BaseModel):
    text: str = Field(min_length=1)
    source: SourceChannel | None = None


class CustomerFeatureLink(BaseModel):
    id: int
    name: str
    priority_score: float | None


class CustomerDetailOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    account_tier: str
    annual_contract_value: float
    request_count: int
    features: list[CustomerFeatureLink]


class CustomerUpdateIn(BaseModel):
    name: str | None = Field(default=None, min_length=1)
    account_tier: AccountTier | None = None
    annual_contract_value: float | None = Field(default=None, ge=0)


class CustomerCreateIn(BaseModel):
    name: str = Field(min_length=1)
    account_tier: AccountTier = AccountTier.FREE_TIER
    annual_contract_value: float = Field(default=0.0, ge=0)


class RoadmapItemOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    sprint_number: int
    sprint_name: str
    feature: FeatureOut


class RoadmapOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    summary: str | None
    created_at: datetime
    items: list[RoadmapItemOut]


class RecommendedFeature(BaseModel):
    id: int
    name: str
    category: str | None
    priority_score: float | None


class DashboardSummary(BaseModel):
    total_requests: int
    unique_features: int
    duplicate_requests: int
    unprocessed_requests: int
    high_priority_features: int
    low_effort_high_value_features: int
    enterprise_requests: int
    recommended_next_sprint: list[RecommendedFeature]
    last_run_at: datetime | None
    roadmap_summary: str | None


class PipelineRunResult(BaseModel):
    features_processed: int
    features: list[FeatureOut]


class UserRegisterIn(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    full_name: str | None = None


class UserLoginIn(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    full_name: str | None


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class JiraConnectIn(BaseModel):
    base_url: str = Field(description="Jira site URL, e.g. https://yourcompany.atlassian.net")
    email: EmailStr = Field(description="Email of the Jira account the API token belongs to")
    api_token: str
    project_key: str = Field(description="Jira project key to pull issues from, e.g. PROJ")


class AdoConnectIn(BaseModel):
    org_url: str = Field(description="Azure DevOps org URL, e.g. https://dev.azure.com/yourorg")
    project: str = Field(description="Azure DevOps project name")
    personal_access_token: str


class IntegrationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    provider: str
    base_url: str
    project_key: str
    last_synced_at: datetime | None
    created_at: datetime


class SyncResult(BaseModel):
    inserted: int
    skipped_duplicates: int


class PipelineRunSummaryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    run_at: datetime
    total_requests: int
    features_processed: int
    roadmap_summary: str | None


class FeatureSnapshotOut(BaseModel):
    name: str
    category: str | None
    complexity: str | None
    priority_score: float | None


class PipelineRunDetailOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    run_at: datetime
    total_requests: int
    features_processed: int
    roadmap_summary: str | None
    feature_snapshot: list[FeatureSnapshotOut]
