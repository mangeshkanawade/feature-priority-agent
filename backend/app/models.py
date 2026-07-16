import enum
from datetime import datetime, timezone

from sqlalchemy import DateTime, Enum, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class SourceChannel(str, enum.Enum):
    EMAIL = "Email"
    JIRA = "Jira"
    AZURE_DEVOPS = "Azure DevOps"
    SUPPORT = "Support"
    SALES = "Sales"
    UAT = "UAT"
    CSV_UPLOAD = "CSV Upload"
    MANUAL_ENTRY = "Manual Entry"


class IntegrationProvider(str, enum.Enum):
    JIRA = "Jira"
    AZURE_DEVOPS = "Azure DevOps"


class AccountTier(str, enum.Enum):
    ENTERPRISE = "Enterprise"
    MID_MARKET = "Mid-Market"
    FREE_TIER = "Free Tier"


class Complexity(str, enum.Enum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"
    VERY_HIGH = "Very High"


class Status(str, enum.Enum):
    BACKLOG = "Backlog"
    PLANNED = "Planned"
    IN_PROGRESS = "In Progress"
    SHIPPED = "Shipped"
    WONT_DO = "Won't Do"


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255))
    full_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Customer(Base):
    __tablename__ = "customers"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(255))
    account_tier: Mapped[AccountTier] = mapped_column(Enum(AccountTier), default=AccountTier.FREE_TIER)
    annual_contract_value: Mapped[float] = mapped_column(Float, default=0.0)

    requests: Mapped[list["RawRequest"]] = relationship(back_populates="customer")


class RawRequest(Base):
    """A single piece of feedback as it arrived from a source channel (Step 1)."""

    __tablename__ = "raw_requests"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    source: Mapped[SourceChannel] = mapped_column(Enum(SourceChannel))
    raw_text: Mapped[str] = mapped_column(Text)
    normalized_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    customer_id: Mapped[int | None] = mapped_column(ForeignKey("customers.id"), nullable=True)
    feature_id: Mapped[int | None] = mapped_column(ForeignKey("features.id"), nullable=True)
    # Set only for requests pulled by a live Jira/ADO sync - e.g. "Jira:PROJ-123" -
    # lets re-running a sync skip issues it already imported instead of duplicating them.
    external_ref: Mapped[str | None] = mapped_column(String(255), nullable=True, unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    customer: Mapped["Customer | None"] = relationship(back_populates="requests")
    feature: Mapped["Feature | None"] = relationship(back_populates="raw_requests")


class Feature(Base):
    """A consolidated, canonical feature produced by the pipeline (Steps 3-10)."""

    __tablename__ = "features"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(255))
    category: Mapped[str | None] = mapped_column(String(120), nullable=True)
    business_goal: Mapped[str | None] = mapped_column(Text, nullable=True)
    customer_intent: Mapped[str | None] = mapped_column(Text, nullable=True)

    complexity: Mapped[Complexity | None] = mapped_column(Enum(Complexity), nullable=True)
    complexity_reasoning: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[Status] = mapped_column(Enum(Status), default=Status.BACKLOG, nullable=False)
    delivered_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    business_impact_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    business_impact_reasoning: Mapped[str | None] = mapped_column(Text, nullable=True)
    sentiment_score: Mapped[float | None] = mapped_column(Float, nullable=True)

    request_count: Mapped[int] = mapped_column(Integer, default=0)
    enterprise_customer_count: Mapped[int] = mapped_column(Integer, default=0)
    total_annual_contract_value: Mapped[float] = mapped_column(Float, default=0.0)

    priority_score: Mapped[float | None] = mapped_column(Float, nullable=True)
    score_breakdown: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    recommendation: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    raw_requests: Mapped[list["RawRequest"]] = relationship(back_populates="feature")
    roadmap_items: Mapped[list["RoadmapItem"]] = relationship(back_populates="feature")

    @property
    def source_channels(self) -> list[str]:
        """Distinct source channels among this feature's linked raw requests -
        surfaced on the Roadmap so a PM can see where the demand came from."""
        return sorted({r.source.value for r in self.raw_requests})


class Roadmap(Base):
    """One generated roadmap run (Step 10). Wiped and recreated on every pipeline
    run - no history of past roadmaps is kept (a "History" page would need a
    dedicated snapshot table, not this one)."""

    __tablename__ = "roadmaps"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    items: Mapped[list["RoadmapItem"]] = relationship(back_populates="roadmap", order_by="RoadmapItem.sprint_number")


class RoadmapItem(Base):
    __tablename__ = "roadmap_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    roadmap_id: Mapped[int] = mapped_column(ForeignKey("roadmaps.id"))
    feature_id: Mapped[int] = mapped_column(ForeignKey("features.id"))
    sprint_number: Mapped[int] = mapped_column(Integer)
    sprint_name: Mapped[str] = mapped_column(String(120))

    roadmap: Mapped["Roadmap"] = relationship(back_populates="items")
    feature: Mapped["Feature"] = relationship(back_populates="roadmap_items")


class Integration(Base):
    """A live connection to an external tracker (Jira or Azure DevOps) that a
    user can sync to pull requests in directly, instead of exporting/uploading
    manually. Credentials are stored encrypted, never in plain text."""

    __tablename__ = "integrations"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    provider: Mapped[IntegrationProvider] = mapped_column(Enum(IntegrationProvider))
    base_url: Mapped[str] = mapped_column(String(500))
    account_email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    project_key: Mapped[str] = mapped_column(String(255))
    encrypted_token: Mapped[str] = mapped_column(Text)
    last_synced_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class PipelineRun(Base):
    """A lightweight log entry written each time the pipeline runs (Steps 3-10),
    so a PO/PM can see run history without this app keeping a full versioned
    snapshot of every field on every Feature. `feature_snapshot` is a small
    point-in-time copy (name/category/complexity/priority_score only) good
    enough for a history detail view, not for diffing exact score changes."""

    __tablename__ = "pipeline_runs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    run_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    total_requests: Mapped[int] = mapped_column(Integer, default=0)
    features_processed: Mapped[int] = mapped_column(Integer, default=0)
    roadmap_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    feature_snapshot: Mapped[list | None] = mapped_column(JSON, nullable=True)


class RateLimitEntry(Base):
    """One row per pipeline-run attempt, keyed by client IP - public-demo
    abuse prevention now that the app has no login. Insert-then-count rather
    than a single mutable counter row, since Vercel's serverless functions
    are concurrent/NullPool (no shared memory, no safe read-modify-write)."""

    __tablename__ = "rate_limit_entries"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    ip_address: Mapped[str] = mapped_column(String(64), index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
