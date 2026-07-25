"""财务模块测试"""

from datetime import date
from app.models.common import Customer, Supplier
from app.models.finance import Receivable, Payable


_rc_counter = 0


def _create_receivable(db, total=10000, paid=0, status="unpaid", due_days=30):
    global _rc_counter
    _rc_counter += 1
    customer = Customer(code=f"RC_CUS_{_rc_counter}", name="应收客户")
    db.add(customer)
    db.flush()
    r = Receivable(
        voucher_no=f"RC-TEST-{customer.id}",
        customer_id=customer.id,
        total_amount=total,
        paid_amount=paid,
        balance=total - paid,
        due_date=date(2026, 8, 1) if due_days > 0 else date(2026, 6, 1),
        status=status,
    )
    db.add(r)
    db.flush()
    return r


def _create_payable(db, total=10000, paid=0, status="unpaid", due_days=30):
    global _rc_counter
    _rc_counter += 1
    supplier = Supplier(code=f"PY_SUP_{_rc_counter}", name="应付供应商")
    db.add(supplier)
    db.flush()
    p = Payable(
        voucher_no=f"PY-TEST-{supplier.id}",
        supplier_id=supplier.id,
        total_amount=total,
        paid_amount=paid,
        balance=total - paid,
        due_date=date(2026, 8, 1) if due_days > 0 else date(2026, 6, 1),
        status=status,
    )
    db.add(p)
    db.flush()
    return p


class TestFinanceSummary:
    def test_summary_empty(self, client, admin_headers):
        resp = client.get("/api/finance/summary", headers=admin_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["total_receivable"] == 0
        assert data["total_payable"] == 0
        assert data["profit"] == 0

    def test_summary_with_data(self, client, db, admin_headers):
        _create_receivable(db, total=50000, paid=20000, status="partial")
        _create_receivable(db, total=30000, paid=30000, status="paid")
        _create_payable(db, total=40000, paid=10000, status="partial")
        db.commit()

        resp = client.get("/api/finance/summary", headers=admin_headers)
        data = resp.json()
        assert data["total_receivable"] == 80000
        assert data["total_paid"] == 50000
        assert data["total_payable"] == 40000
        assert data["total_paid_payable"] == 10000
        assert data["profit"] == 40000  # 80000 - 40000


class TestReceivablePay:
    def test_pay_full_amount(self, client, db, admin_headers):
        r = _create_receivable(db, total=10000, paid=0, status="unpaid")
        db.commit()

        resp = client.post(f"/api/finance/receivable/{r.id}/pay",
                           json={"amount": 10000}, headers=admin_headers)
        assert resp.status_code == 200

        db.refresh(r)
        assert r.paid_amount == 10000
        assert r.balance == 0
        assert r.status == "paid"

    def test_pay_partial(self, client, db, admin_headers):
        r = _create_receivable(db, total=10000, paid=0, status="unpaid")
        db.commit()

        resp = client.post(f"/api/finance/receivable/{r.id}/pay",
                           json={"amount": 3000}, headers=admin_headers)
        assert resp.status_code == 200

        db.refresh(r)
        assert r.paid_amount == 3000
        assert r.balance == 7000
        assert r.status == "partial"

    def test_pay_exceeds_balance(self, client, db, admin_headers):
        r = _create_receivable(db, total=5000, paid=0, status="unpaid")
        db.commit()

        resp = client.post(f"/api/finance/receivable/{r.id}/pay",
                           json={"amount": 99999}, headers=admin_headers)
        assert resp.status_code == 400
        assert "大于" in resp.json()["detail"]

    def test_pay_nonexistent(self, client, admin_headers):
        resp = client.post("/api/finance/receivable/99999/pay",
                           json={"amount": 100}, headers=admin_headers)
        assert resp.status_code == 404


class TestPayablePay:
    def test_pay_full_amount(self, client, db, admin_headers):
        p = _create_payable(db, total=20000, paid=0, status="unpaid")
        db.commit()

        resp = client.post(f"/api/finance/payable/{p.id}/pay",
                           json={"amount": 20000}, headers=admin_headers)
        assert resp.status_code == 200

        db.refresh(p)
        assert p.paid_amount == 20000
        assert p.balance == 0
        assert p.status == "paid"

    def test_pay_exceeds_balance(self, client, db, admin_headers):
        p = _create_payable(db, total=5000, paid=0, status="unpaid")
        db.commit()

        resp = client.post(f"/api/finance/payable/{p.id}/pay",
                           json={"amount": 99999}, headers=admin_headers)
        assert resp.status_code == 400


class TestFinanceList:
    def test_list_receivable(self, client, db, admin_headers):
        _create_receivable(db, total=10000)
        _create_receivable(db, total=20000)
        db.commit()

        resp = client.get("/api/finance/receivable", headers=admin_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 2
        assert len(data["data"]) == 2
        # 按倒序排列，最新的在前
        assert data["data"][0]["total_amount"] == 20000

    def test_list_payable(self, client, db, admin_headers):
        _create_payable(db, total=15000)
        _create_payable(db, total=25000)
        db.commit()

        resp = client.get("/api/finance/payable", headers=admin_headers)
        assert resp.status_code == 200
        data = resp.json()
        assert data["total"] == 2
