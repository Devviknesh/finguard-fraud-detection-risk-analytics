def _auth_header(client, email: str, password: str) -> dict:
    res = client.post("/api/v1/auth/login", json={"email": email, "password": password})
    assert res.status_code == 200, res.text
    token = res.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


def test_health_and_ready_endpoints(client):
    assert client.get("/health").json()["status"] == "ok"
    assert client.get("/ready").json()["database"] == "connected"


def test_auth_login_invalid_and_unauthenticated_blocked(client):
    assert client.get("/api/v1/transactions").status_code == 401
    bad = client.post("/api/v1/auth/login", json={"email": "admin@finguard.in", "password": "WrongPassword!"})
    assert bad.status_code == 401


def test_end_to_end_simulation_alert_investigation_audit_and_rbac(client):
    analyst_headers = _auth_header(client, "analyst.demo@finguard.in", "DemoAnalyst@2026")
    auditor_headers = _auth_header(client, "auditor.demo@finguard.in", "DemoAuditor@2026")
    demo_admin_headers = _auth_header(client, "admin.demo@finguard.in", "DemoAdmin@2026")
    admin_headers = _auth_header(client, "admin@finguard.in", "AdminPass!123")

    # 1. Simulate a normal transaction -> low risk, no alert
    normal_res = client.post(
        "/api/v1/transactions/simulate",
        headers=analyst_headers,
        json={
            "customer_id": 1,
            "amount": 2200,
            "transaction_type": "PURCHASE",
            "channel": "UPI",
            "merchant_name": "BigBasket Fresh",
            "merchant_category": "Retail & Groceries",
            "city": "Mumbai",
            "country": "India",
            "device_id": "DEV-0001-HOME",
            "status": "SUCCESS",
            "occurred_at": "2026-12-01T10:00:00Z",
        },
    )
    assert normal_res.status_code == 201
    assert normal_res.json()["risk_assessment"]["risk_score"] == 0
    assert normal_res.json()["alert_created"] is False

    # 2. Simulate suspicious critical transaction -> high/critical score & alert created
    susp_res = client.post(
        "/api/v1/transactions/simulate",
        headers=analyst_headers,
        json={
            "customer_id": 1,
            "amount": 125000,
            "transaction_type": "TRANSFER",
            "channel": "IMPS",
            "merchant_name": "GlobalWire Remit",
            "merchant_category": "Cross-Border Remittance",
            "city": "London",
            "country": "UK",
            "device_id": "DEV-ROGUE-777",
            "status": "SUCCESS",
            "occurred_at": "2026-12-01T10:20:00Z",
        },
    )
    assert susp_res.status_code == 201
    susp_body = susp_res.json()
    assert susp_body["risk_assessment"]["risk_score"] >= 80
    assert susp_body["risk_assessment"]["risk_level"] == "CRITICAL"
    assert susp_body["alert_created"] is True
    alert_id = susp_body["alert"]["id"]
    tx_id = susp_body["transaction"]["id"]

    # 3. Verify transaction detail & pagination & filtering
    detail_res = client.get(f"/api/v1/transactions/{tx_id}", headers=analyst_headers)
    assert detail_res.status_code == 200
    assert len(detail_res.json()["risk_assessment"]["factors"]) >= 3

    list_res = client.get("/api/v1/transactions?page=1&page_size=2&risk_level=CRITICAL", headers=analyst_headers)
    assert list_res.status_code == 200
    assert list_res.json()["total"] >= 1

    # 4. Analyst updates alert status and adds investigation note
    patch_res = client.patch(
        f"/api/v1/alerts/{alert_id}/status",
        headers=analyst_headers,
        json={"status": "CONFIRMED_FRAUD", "resolution_reason": "Unauthorized foreign device transfer"},
    )
    assert patch_res.status_code == 200
    assert patch_res.json()["status"] == "CONFIRMED_FRAUD"

    note_res = client.post(
        f"/api/v1/alerts/{alert_id}/notes",
        headers=analyst_headers,
        json={"note_text": "Verified with customer profile baseline."},
    )
    assert note_res.status_code == 201

    # 5. RBAC: Auditor cannot mutate alerts, add notes, simulate transactions, or edit rules
    assert (
        client.patch(
            f"/api/v1/alerts/{alert_id}/status",
            headers=auditor_headers,
            json={"status": "RESOLVED"},
        ).status_code
        == 403
    )
    assert (
        client.post(
            f"/api/v1/alerts/{alert_id}/notes",
            headers=auditor_headers,
            json={"note_text": "Should fail"},
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/v1/transactions/simulate",
            headers=auditor_headers,
            json={"customer_id": 1, "amount": 500},
        ).status_code
        == 403
    )

    # 6. RBAC: Analyst cannot read audit logs or mutate global risk rules
    assert client.get("/api/v1/audit-logs", headers=analyst_headers).status_code == 403
    assert client.patch("/api/v1/risk-rules/1", headers=analyst_headers, json={"weight": 50}).status_code == 403

    # 7. Demo safety: Demo Admin cannot modify global threshold or create users
    assert (
        client.patch(
            "/api/v1/risk-rules/config/threshold",
            headers=demo_admin_headers,
            json={"alert_threshold": 50, "description": "Should block demo admin"},
        ).status_code
        == 403
    )
    assert (
        client.post(
            "/api/v1/users",
            headers=demo_admin_headers,
            json={"email": "new@finguard.in", "full_name": "New Analyst", "password": "Password!123", "role": "analyst"},
        ).status_code
        == 403
    )

    # 8. Real Admin CAN update rules & Auditor CAN read audit logs and export CSV
    assert client.patch("/api/v1/risk-rules/1", headers=admin_headers, json={"weight": 25}).status_code == 200
    audit_res = client.get("/api/v1/audit-logs", headers=auditor_headers)
    assert audit_res.status_code == 200
    actions = {item["action"] for item in audit_res.json()["items"]}
    assert {"TRANSACTION_SIMULATED", "FRAUD_ALERT_CREATED", "ALERT_STATUS_UPDATED", "INVESTIGATION_NOTE_ADDED"}.issubset(
        actions
    )

    csv_tx = client.get("/api/v1/transactions/export", headers=auditor_headers)
    assert csv_tx.status_code == 200
    assert "Transaction Ref" in csv_tx.text

    csv_al = client.get("/api/v1/alerts/export", headers=auditor_headers)
    assert csv_al.status_code == 200
    assert "Alert Ref" in csv_al.text

    # 9. Input validation check
    bad_sim = client.post(
        "/api/v1/transactions/simulate",
        headers=analyst_headers,
        json={"customer_id": 1, "amount": -500},
    )
    assert bad_sim.status_code == 422

    # 10. Analytics summary & model performance
    sum_res = client.get("/api/v1/analytics/summary", headers=auditor_headers)
    assert sum_res.status_code == 200
    assert sum_res.json()["total_transactions"] >= 6
    assert client.get("/api/v1/analytics/model-performance", headers=auditor_headers).status_code == 200


def test_demo_session_isolation(client):
    sess_a = client.post(
        "/api/v1/auth/demo-login",
        json={"role": "analyst"},
        headers={"X-Demo-Session": "aaaa1111bbbb2222cccc3333"},
    )
    assert sess_a.status_code == 200
    headers_a = {"Authorization": f"Bearer {sess_a.json()['access_token']}"}

    sess_b = client.post(
        "/api/v1/auth/demo-login",
        json={"role": "analyst"},
        headers={"X-Demo-Session": "dddd4444eeee5555ffff6666"},
    )
    assert sess_b.status_code == 200
    headers_b = {"Authorization": f"Bearer {sess_b.json()['access_token']}"}

    # Session A simulates a critical transaction and writes a private investigation note
    sim_a = client.post(
        "/api/v1/transactions/simulate",
        headers=headers_a,
        json={
            "customer_id": 1,
            "amount": 135000,
            "transaction_type": "TRANSFER",
            "channel": "IMPS",
            "merchant_name": "PrivateWire",
            "merchant_category": "Cross-Border Remittance",
            "city": "London",
            "country": "UK",
            "device_id": "DEV-ISOLATION-999",
            "status": "SUCCESS",
            "occurred_at": "2026-12-01T20:45:00Z",
        },
    )
    assert sim_a.status_code == 201
    tx_a_id = sim_a.json()["transaction"]["id"]
    alert_a_id = sim_a.json()["alert"]["id"]

    note_a = client.post(
        f"/api/v1/alerts/{alert_a_id}/notes",
        headers=headers_a,
        json={"note_text": "Session A confidential investigation note"},
    )
    assert note_a.status_code == 201

    # Session B must NOT be able to access Session A's simulated tx, alert, or note
    assert client.get(f"/api/v1/transactions/{tx_a_id}", headers=headers_b).status_code == 404
    assert client.get(f"/api/v1/alerts/{alert_a_id}", headers=headers_b).status_code == 404
    tx_list_b = client.get("/api/v1/transactions?search=PrivateWire", headers=headers_b)
    assert tx_list_b.status_code == 200
    assert tx_list_b.json()["total"] == 0
