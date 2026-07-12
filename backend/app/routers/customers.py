from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models import Customer, RawRequest
from app.schemas import CustomerCreateIn, CustomerDetailOut, CustomerFeatureLink, CustomerUpdateIn

router = APIRouter(prefix="/api/customers", tags=["customers"])


def _to_detail_out(customer: Customer) -> CustomerDetailOut:
    seen: dict[int, CustomerFeatureLink] = {}
    for raw_request in customer.requests:
        if raw_request.feature_id and raw_request.feature_id not in seen:
            seen[raw_request.feature_id] = CustomerFeatureLink(
                id=raw_request.feature.id,
                name=raw_request.feature.name,
                priority_score=raw_request.feature.priority_score,
            )

    return CustomerDetailOut(
        id=customer.id,
        name=customer.name,
        account_tier=customer.account_tier.value,
        annual_contract_value=customer.annual_contract_value,
        request_count=len(customer.requests),
        features=sorted(seen.values(), key=lambda f: f.priority_score or 0, reverse=True),
    )


@router.get("", response_model=list[CustomerDetailOut])
def list_customers(db: Session = Depends(get_db)):
    customers = (
        db.query(Customer)
        .options(joinedload(Customer.requests).joinedload(RawRequest.feature))
        .order_by(Customer.annual_contract_value.desc())
        .all()
    )
    return [_to_detail_out(customer) for customer in customers]


@router.post("", response_model=CustomerDetailOut, status_code=201)
def create_customer(payload: CustomerCreateIn, db: Session = Depends(get_db)):
    customer = Customer(
        name=payload.name,
        account_tier=payload.account_tier,
        annual_contract_value=payload.annual_contract_value,
    )
    db.add(customer)
    db.commit()
    db.refresh(customer)
    return _to_detail_out(customer)


@router.patch("/{customer_id}", response_model=CustomerDetailOut)
def update_customer(customer_id: int, payload: CustomerUpdateIn, db: Session = Depends(get_db)):
    customer = (
        db.query(Customer)
        .options(joinedload(Customer.requests).joinedload(RawRequest.feature))
        .filter(Customer.id == customer_id)
        .first()
    )
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")

    update_data = payload.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(customer, field, value)

    db.commit()
    db.refresh(customer)
    return _to_detail_out(customer)
