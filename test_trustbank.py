import os
import sys

sys.path.insert(0, os.path.dirname(__file__))

if os.path.exists("trustbank.db"):
    os.remove("trustbank.db")

from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

results = []


def check(name, condition, extra=""):
    status = "PASS" if condition else "FAIL"
    results.append((name, status, extra))
    print(f"[{status}] {name} {extra}")


def register(username, password="Password123", role="customer"):
    return client.post("/api/auth/register", json={"username": username, "password": password, "role": role})


def login(username, password="Password123"):
    return client.post("/api/auth/login", json={"username": username, "password": password})


def auth_header(token):
    return {"Authorization": f"Bearer {token}"}


r = register("alice")
check("Register alice -> 201", r.status_code == 201, r.text)
check("Register alice balance default 10000.0", r.json().get("balance") == 10000.0, r.text)
check("Register alice no hashed_password leaked", "hashed_password" not in r.json())

r = register("alice")
check("Register duplicate alice -> 409", r.status_code == 409, r.text)
check("Duplicate error code USER_ALREADY_EXISTS", r.json().get("error") == "USER_ALREADY_EXISTS", r.text)

r = register("bob")
check("Register bob -> 201", r.status_code == 201, r.text)

r = register("admin1", password="AdminPass123", role="admin")
check("Register admin1 -> 201", r.status_code == 201, r.text)

r = login("alice", "wrongpassword")
check("Login wrong password -> 401", r.status_code == 401, r.text)
check("Login wrong password error code INVALID_CREDENTIALS", r.json().get("error") == "INVALID_CREDENTIALS", r.text)

r = login("alice")
check("Login alice -> 200", r.status_code == 200, r.text)
alice_token = r.json().get("access_token")
check("Login returns access_token", bool(alice_token))
check("Login returns expires_in 600s", r.json().get("expires_in") == 600, r.text)

r = login("bob")
check("Login bob -> 200", r.status_code == 200, r.text)
bob_token = r.json().get("access_token")

r = login("admin1", "AdminPass123")
check("Login admin1 -> 200", r.status_code == 200, r.text)
admin_token = r.json().get("access_token")

r = client.get("/api/account/balance", headers=auth_header(alice_token))
check("Get balance alice -> 200", r.status_code == 200, r.text)
check("Balance alice is 10000.0", r.json().get("balance") == 10000.0, r.text)

r = client.get("/api/account/balance")
check("Get balance no token -> 401", r.status_code == 401, r.text)
check("No token error code INVALID_TOKEN", r.json().get("error") == "INVALID_TOKEN", r.text)

r = client.get("/api/account/balance", headers=auth_header("invalid.token.value"))
check("Get balance invalid token -> 401", r.status_code == 401, r.text)

r = client.post(
    "/api/account/transfer",
    json={"to_username": "alice", "amount": 100, "note": "self"},
    headers=auth_header(alice_token),
)
check("Self transfer -> 400", r.status_code == 400, r.text)
check("Self transfer error code INVALID_TRANSFER", r.json().get("error") == "INVALID_TRANSFER", r.text)

r = client.post(
    "/api/account/transfer",
    json={"to_username": "ghost_user", "amount": 100, "note": "test"},
    headers=auth_header(alice_token),
)
check("Transfer to nonexistent user -> 404", r.status_code == 404, r.text)
check("Nonexistent recipient error code RECIPIENT_NOT_FOUND", r.json().get("error") == "RECIPIENT_NOT_FOUND", r.text)

r = client.post(
    "/api/account/transfer",
    json={"to_username": "bob", "amount": 999999, "note": "too much"},
    headers=auth_header(alice_token),
)
check("Transfer insufficient balance -> 400", r.status_code == 400, r.text)
check("Insufficient balance error code INSUFFICIENT_BALANCE", r.json().get("error") == "INSUFFICIENT_BALANCE", r.text)

r = client.post(
    "/api/account/transfer",
    json={"to_username": "bob", "amount": -50, "note": "negative"},
    headers=auth_header(alice_token),
)
check("Transfer negative amount -> 422", r.status_code == 422, r.text)
check("Negative amount error code VALIDATION_ERROR", r.json().get("error") == "VALIDATION_ERROR", r.text)

r = client.post(
    "/api/account/transfer",
    json={"to_username": "bob", "amount": 1500, "note": "gift"},
    headers=auth_header(alice_token),
)
check("Valid transfer alice->bob -> 200", r.status_code == 200, r.text)
check("Sender balance reduced to 8500.0", r.json().get("from_balance") == 8500.0, r.text)

r = client.get("/api/account/balance", headers=auth_header(bob_token))
check("Bob balance increased to 11500.0", r.json().get("balance") == 11500.0, r.text)

r = client.post(
    "/api/auth/change-password",
    json={"old_password": "wrongold", "new_password": "NewPassword123"},
    headers=auth_header(bob_token),
)
check("Change password wrong old -> 401", r.status_code == 401, r.text)

r = client.post(
    "/api/auth/change-password",
    json={"old_password": "Password123", "new_password": "Password123"},
    headers=auth_header(bob_token),
)
check("Change password same as old -> 400", r.status_code == 400, r.text)

r = client.post(
    "/api/auth/change-password",
    json={"old_password": "Password123", "new_password": "NewPassword123"},
    headers=auth_header(bob_token),
)
check("Change password success -> 200", r.status_code == 200, r.text)

r = login("bob", "NewPassword123")
check("Login with new password -> 200", r.status_code == 200, r.text)

r = login("bob", "Password123")
check("Login with old password -> 401", r.status_code == 401, r.text)

r = client.get("/api/admin/users", headers=auth_header(alice_token))
check("Customer access admin route -> 403", r.status_code == 403, r.text)
check("Customer admin access error code PERMISSION_DENIED", r.json().get("error") == "PERMISSION_DENIED", r.text)

r = client.get("/api/admin/users", headers=auth_header(admin_token))
check("Admin access admin route -> 200", r.status_code == 200, r.text)
check("Admin route returns user list total >= 3", r.json().get("total", 0) >= 3, r.text)

r = client.post("/api/auth/register", json={"username": "ab", "password": "Password123"})
check("Register invalid username length -> 422", r.status_code == 422, r.text)
check("Invalid input error code VALIDATION_ERROR", r.json().get("error") == "VALIDATION_ERROR", r.text)

failed = [x for x in results if x[1] == "FAIL"]
print(f"\n{len(results) - len(failed)}/{len(results)} PASSED")
if failed:
    print("FAILED CASES:")
    for name, status, extra in failed:
        print(f" - {name}: {extra}")
    sys.exit(1)
else:
    print("ALL TEST CASES PASSED")
