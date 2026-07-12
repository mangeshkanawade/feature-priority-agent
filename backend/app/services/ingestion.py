"""Steps 1-2: Collect feature requests from multiple channels and normalize the text."""

import csv
import io
import json
import re

from pydantic import ValidationError
from sqlalchemy.orm import Session

from app.models import AccountTier, Customer, RawRequest, SourceChannel
from app.schemas import ManualRequestIn

# Sample dataset mirroring the worked examples in the spec doc: the same
# "Dark Mode" / "PDF Export" features requested across different channels
# and phrasings, plus enterprise customers with ACV so Step 6 (customer
# impact) has something meaningful to weigh.
SAMPLE_CUSTOMERS = [
    {"name": "Company A", "account_tier": AccountTier.ENTERPRISE, "annual_contract_value": 500_000.0},
    {"name": "Company B", "account_tier": AccountTier.ENTERPRISE, "annual_contract_value": 300_000.0},
    {"name": "Company C", "account_tier": AccountTier.MID_MARKET, "annual_contract_value": 20_000.0},
    {"name": "Company D", "account_tier": AccountTier.FREE_TIER, "annual_contract_value": 0.0},
]

SAMPLE_REQUESTS = [
    # Dark Mode - same feature, five different phrasings/channels (Steps 1 & 5 example)
    {"source": SourceChannel.EMAIL, "raw_text": "Need dark mode ASAP!!", "customer": "Company A"},
    {"source": SourceChannel.JIRA, "raw_text": "Please add Night Theme", "customer": "Company B"},
    {"source": SourceChannel.SUPPORT, "raw_text": "Dashboard is too bright", "customer": "Company C"},
    {"source": SourceChannel.SALES, "raw_text": "Customer requested Black UI", "customer": "Company A"},
    {"source": SourceChannel.UAT, "raw_text": "Dark theme required", "customer": "Company D"},
    # PDF Export - five differently-worded requests (Step 5 example)
    {"source": SourceChannel.EMAIL, "raw_text": "Need PDF Export", "customer": "Company C"},
    {"source": SourceChannel.JIRA, "raw_text": "Export Reports", "customer": "Company C"},
    {"source": SourceChannel.SUPPORT, "raw_text": "Can we download as PDF?", "customer": "Company D"},
    {"source": SourceChannel.SALES, "raw_text": "Customer wants to generate PDF", "customer": "Company B"},
    {"source": SourceChannel.UAT, "raw_text": "Save Report as PDF", "customer": "Company A"},
    # Other backlog items referenced in the doc's categorization/complexity tables
    {"source": SourceChannel.SUPPORT, "raw_text": "Login with Google please", "customer": "Company C"},
    {"source": SourceChannel.JIRA, "raw_text": "Invoice approval workflow is missing", "customer": "Company A"},
    {"source": SourceChannel.SUPPORT, "raw_text": "Dashboard is really slow to load", "customer": "Company B"},
    {"source": SourceChannel.SALES, "raw_text": "Customer needs multi-language support", "customer": "Company A"},
    {"source": SourceChannel.EMAIL, "raw_text": "Would like offline mode for the mobile app", "customer": "Company D"},
]

_NOISE_PATTERN = re.compile(r"[!?.]+")
_WHITESPACE_PATTERN = re.compile(r"\s+")


def normalize_text(raw_text: str) -> str:
    """Step 2: strip punctuation/tone noise so Claude reasons about meaning, not phrasing."""
    text = _NOISE_PATTERN.sub("", raw_text)
    text = _WHITESPACE_PATTERN.sub(" ", text).strip()
    if text and not re.match(r"(?i)^(need|please|can we|customer|want)", text):
        text = f"Need {text[0].lower()}{text[1:]}"
    return text


def get_or_create_customer(db: Session, name: str, account_tier: AccountTier = AccountTier.FREE_TIER, acv: float = 0.0) -> Customer:
    customer = db.query(Customer).filter(Customer.name == name).first()
    if customer:
        return customer
    customer = Customer(name=name, account_tier=account_tier, annual_contract_value=acv)
    db.add(customer)
    db.flush()
    return customer


def load_sample_data(db: Session) -> int:
    """Seeds the sample customers + requests from the spec doc. Returns count inserted."""
    customer_lookup = {c["name"]: c for c in SAMPLE_CUSTOMERS}
    inserted = 0
    for item in SAMPLE_REQUESTS:
        customer_info = customer_lookup[item["customer"]]
        customer = get_or_create_customer(
            db,
            customer_info["name"],
            customer_info["account_tier"],
            customer_info["annual_contract_value"],
        )
        raw_request = RawRequest(
            source=item["source"],
            raw_text=item["raw_text"],
            normalized_text=normalize_text(item["raw_text"]),
            customer_id=customer.id,
        )
        db.add(raw_request)
        inserted += 1
    db.commit()
    return inserted


def decode_text(file_bytes: bytes) -> str:
    """Best-effort text decode so upload isn't gated by file extension: tries UTF-8
    first (the common case), then falls back to Latin-1 (which never raises, since
    it maps every byte to a code point) for files saved with a different encoding.
    Rejects the result if it's mostly non-printable - i.e. actually binary data
    (image, PDF, executable) rather than misencoded text."""
    try:
        text = file_bytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = file_bytes.decode("latin-1")

    if not text.strip():
        raise ValueError("File is empty.")

    printable = sum(1 for ch in text if ch.isprintable() or ch in "\n\r\t")
    if printable / len(text) < 0.9:
        raise ValueError("File does not appear to contain readable text.")
    return text


def detect_format(text: str) -> str:
    """Sniffs content instead of trusting the file extension, so uploads work
    regardless of what the file is named or saved as."""
    stripped = text.strip()
    if stripped[:1] in "[{":
        try:
            json.loads(stripped)
            return "json"
        except json.JSONDecodeError:
            pass

    first_line = next((line for line in text.splitlines() if line.strip()), "")
    if "," in first_line:
        try:
            csv.Sniffer().sniff(first_line)
            return "csv"
        except csv.Error:
            pass
        # Sniffer can be overly strict on a single header line; a comma-separated
        # header containing recognizable column names is a strong enough signal.
        lowered = first_line.lower()
        if "raw_text" in lowered or "source" in lowered:
            return "csv"

    return "txt"


def load_upload(db: Session, file_bytes: bytes) -> int:
    """Single entry point for any uploaded file: decodes the bytes regardless of
    encoding, sniffs whether the content is JSON/CSV/plain-text regardless of the
    file's name or extension, and dispatches to the matching loader."""
    text = decode_text(file_bytes)
    fmt = detect_format(text)
    if fmt == "json":
        return _load_json_text(db, text)
    if fmt == "csv":
        return _load_csv_text(db, text)
    return load_bulk_text(db, text, SourceChannel.CSV_UPLOAD)


def load_csv(db: Session, file_bytes: bytes) -> int:
    """CSV columns expected: source, raw_text, customer_name[, account_tier, annual_contract_value].
    Unknown sources fall back to CSV Upload; customer fields are optional."""
    return _load_csv_text(db, decode_text(file_bytes))


def _load_csv_text(db: Session, text: str) -> int:
    reader = csv.DictReader(io.StringIO(text))
    inserted = 0
    for row in reader:
        raw_text = (row.get("raw_text") or "").strip()
        if not raw_text:
            continue

        source_value = (row.get("source") or "").strip()
        try:
            source = SourceChannel(source_value) if source_value else SourceChannel.CSV_UPLOAD
        except ValueError:
            source = SourceChannel.CSV_UPLOAD

        customer_id = None
        customer_name = (row.get("customer_name") or "").strip()
        if customer_name:
            tier_value = (row.get("account_tier") or "").strip()
            try:
                tier = AccountTier(tier_value) if tier_value else AccountTier.FREE_TIER
            except ValueError:
                tier = AccountTier.FREE_TIER
            acv_value = row.get("annual_contract_value") or "0"
            try:
                acv = float(acv_value)
            except ValueError:
                acv = 0.0
            customer = get_or_create_customer(db, customer_name, tier, acv)
            customer_id = customer.id

        raw_request = RawRequest(
            source=source,
            raw_text=raw_text,
            normalized_text=normalize_text(raw_text),
            customer_id=customer_id,
        )
        db.add(raw_request)
        inserted += 1
    db.commit()
    return inserted


def create_manual_request(db: Session, payload: ManualRequestIn) -> RawRequest:
    """A single ad-hoc request typed directly into the app - not part of a bulk import."""
    source = payload.source or SourceChannel.MANUAL_ENTRY
    customer_id = None
    if payload.customer_name:
        customer = get_or_create_customer(
            db,
            payload.customer_name.strip(),
            payload.account_tier or AccountTier.FREE_TIER,
            payload.annual_contract_value or 0.0,
        )
        customer_id = customer.id

    raw_text = payload.raw_text.strip()
    raw_request = RawRequest(
        source=source,
        raw_text=raw_text,
        normalized_text=normalize_text(raw_text),
        customer_id=customer_id,
    )
    db.add(raw_request)
    db.commit()
    db.refresh(raw_request)
    return raw_request


def load_txt(db: Session, file_bytes: bytes) -> int:
    """Plain text upload: one request per line, reusing load_bulk_text's logic."""
    return load_bulk_text(db, decode_text(file_bytes), SourceChannel.CSV_UPLOAD)


def load_json(db: Session, file_bytes: bytes) -> int:
    """JSON upload: an array of objects shaped like ManualRequestIn
    (source, raw_text, customer_name, account_tier, annual_contract_value)."""
    return _load_json_text(db, decode_text(file_bytes))


def _load_json_text(db: Session, text: str) -> int:
    try:
        items = json.loads(text)
    except json.JSONDecodeError as exc:
        raise ValueError("Could not parse file as JSON.") from exc

    if not isinstance(items, list):
        raise ValueError("JSON file must contain an array of request objects.")

    inserted = 0
    for item in items:
        try:
            payload = ManualRequestIn.model_validate(item)
        except ValidationError:
            continue
        create_manual_request(db, payload)
        inserted += 1
    return inserted


def load_bulk_text(db: Session, text: str, source: SourceChannel) -> int:
    """One request per line, no per-row customer/source metadata - for quickly
    pasting a list of items without building a CSV."""
    inserted = 0
    for line in text.splitlines():
        raw_text = line.strip()
        if not raw_text:
            continue
        raw_request = RawRequest(
            source=source,
            raw_text=raw_text,
            normalized_text=normalize_text(raw_text),
            customer_id=None,
        )
        db.add(raw_request)
        inserted += 1
    db.commit()
    return inserted
