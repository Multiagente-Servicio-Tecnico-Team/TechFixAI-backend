from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient

from app.accounts.session import SessionCustomer
from app.adapters.api.customers import create_customer_router


class FakeCustomers:
    def __init__(self):
        self.rows = []

    def create_customer(self, *, draft, actor_id):
        row = {"id": 1, "display_name": draft.display_name, "phone": draft.phone,
               "email": draft.email, "origin": draft.origin.value, "user_id": None,
               "created_by_user_id": actor_id, "account_linked": False}
        self.rows.append(row)
        return row

    def list_customers(self, **_filters):
        return {"items": list(self.rows), "total": len(self.rows)}

    def get_customer(self, customer_id):
        return next((row for row in self.rows if row["id"] == customer_id), None)


def make_client(repository, *, allowed=True):
    app = FastAPI()

    def require_admin():
        if not allowed:
            raise HTTPException(status_code=403, detail="admin_only")
        return SessionCustomer(9, "Admin", None, "admin@example.com", "ADMIN")

    app.include_router(create_customer_router(require_admin=require_admin, repository_factory=lambda: repository))
    return TestClient(app)


def test_admin_can_create_manual_customer_without_creating_user():
    repository = FakeCustomers()
    response = make_client(repository).post("/api/admin/customers", json={
        "display_name": "Cliente Presencial", "phone": "987654321", "email": None
    })
    assert response.status_code == 201
    assert response.json()["origin"] == "MANUAL"
    assert response.json()["user_id"] is None
    assert response.json()["created_by_user_id"] == 9


def test_customer_admin_routes_require_admin_role():
    response = make_client(FakeCustomers(), allowed=False).get("/api/admin/customers")
    assert response.status_code == 403


def test_admin_identity_lookup_returns_normalized_customer_data():
    result = {
        "document_type": "DNI", "document_number": "46027897",
        "display_name": "DELGADO HUAMANI ROXANA KARINA", "address": None,
        "status": None, "condition": None,
    }
    client = make_client(FakeCustomers())
    # Inject the provider boundary through the router factory in an isolated test app.
    app = FastAPI()
    app.include_router(create_customer_router(
        require_admin=lambda: SessionCustomer(9, "Admin", None, "admin@example.com", "ADMIN"),
        identity_lookup=lambda kind, number: result if (kind, number) == ("DNI", "46027897") else {},
    ))
    response = TestClient(app).get("/api/admin/identity-lookup?document_type=DNI&document_number=46027897")
    assert response.status_code == 200
    assert response.json()["display_name"] == result["display_name"]
    assert response.headers["cache-control"] == "no-store"


def test_identity_lookup_rejects_wrong_document_length_before_provider_call():
    called = False

    def lookup(_kind, _number):
        nonlocal called
        called = True
        return {}

    app = FastAPI()
    app.include_router(create_customer_router(
        require_admin=lambda: SessionCustomer(9, "Admin", None, "admin@example.com", "ADMIN"),
        identity_lookup=lookup,
    ))
    response = TestClient(app).get("/api/admin/identity-lookup?document_type=DNI&document_number=1234567")
    assert response.status_code == 422
    assert not called


def test_customer_create_rejects_extra_identity_fields():
    response = make_client(FakeCustomers()).post("/api/admin/customers", json={
        "display_name": "Cliente", "phone": "987654321", "user_id": 99
    })
    assert response.status_code == 422
