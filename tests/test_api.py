import pytest
import uuid
from playwright.sync_api import APIRequestContext

BASE_URL = "http://127.0.0.1:5000"
PERSON_ID = "79991234567"
TOKEN = "mock_token_luna_nebus_2026"

created_transaction_id = "f50caded-2375-471a-9dfa-c02cf3890a8b"


@pytest.fixture(scope="session")
def api_context(playwright) -> APIRequestContext:
    context = playwright.request.new_context(
        base_url=BASE_URL,
        extra_http_headers={
            "Accept": "application/json",
            "Content-Type": "application/json",
            "Authorization": f"Bearer {TOKEN}",
        },
    )
    yield context
    context.dispose()


def test_1_health_check_positive(api_context: APIRequestContext):
    url = f"/payment-history/v2/persons/{PERSON_ID}/payments?rows=50&startDate=2017-05-10T00:00:00+03:00&endDate=2017-05-10T23:59:59+03:00"
    response = api_context.get(url)
    assert response.status == 200


def test_2_check_balance_positive(api_context: APIRequestContext):
    response = api_context.get(f"/sinap/api/v2/persons/{PERSON_ID}/accounts")
    assert response.status == 200
    assert response.json()["accounts"]["balance"]["amount"] > 0


def test_3_create_payment_positive(api_context: APIRequestContext):
    global created_transaction_id
    payload = {
        "id": created_transaction_id,
        "sum": {"amount": 1.00, "currency": "643"},
        "paymentMethod": {"type": "Account", "accountId": "643"},
        "fields": {"account": f"+{PERSON_ID}"},
    }
    response = api_context.post(
        "/sinap/api/v2/terms/99/payments", data=payload
    )
    assert response.status == 200


def test_4_verify_payment_status_positive(api_context: APIRequestContext):
    global created_transaction_id
    response = api_context.get(
        f"/sinap/api/v2/payments/{created_transaction_id}/status"
    )
    assert response.status == 200
    assert response.json()["status"] == "SUCCESS"


def test_1_1_health_check_no_token(playwright):
    """Сценарий 1.1: Отправка запроса без токена вообще"""
    context = playwright.request.new_context(base_url=BASE_URL)
    response = context.get(
        f"/payment-history/v2/persons/{PERSON_ID}/payments"
    )
    assert response.status == 401
    context.dispose()


def test_1_2_health_check_invalid_token(playwright):
    """Сценарий 1.2: Отправка запроса с некорректным токеном"""
    context = playwright.request.new_context(
        base_url=BASE_URL,
        extra_http_headers={"Authorization": "Bearer trash_token_123"},
    )
    response = context.get(
        f"/payment-history/v2/persons/{PERSON_ID}/payments"
    )
    assert response.status == 401
    context.dispose()


def test_1_3_health_check_invalid_dates(api_context: APIRequestContext):
    """Сценарий 1.3: Нарушение бизнес-логики дат"""
    url = f"/payment-history/v2/persons/{PERSON_ID}/payments?startDate=2026-06-17&endDate=2017-05-10"
    response = api_context.get(url)
    assert response.status == 400


def test_2_1_check_balance_invalid_user(api_context: APIRequestContext):
    """Сценарий 2.1: Некорректный ID кошелька (буквы)"""
    response = api_context.get("/sinap/api/v2/persons/INVALID_ID/accounts")
    assert response.status == 400


def test_2_2_check_balance_wrong_token(playwright):
    """Сценарий 2.2: Запрос баланса с неверным токеном"""
    context = playwright.request.new_context(
        base_url=BASE_URL,
        extra_http_headers={"Authorization": "Bearer expired_token_abc"},
    )
    response = context.get(f"/sinap/api/v2/persons/{PERSON_ID}/accounts")
    assert response.status == 401
    context.dispose()


def test_2_3_check_balance_invalid_currency(api_context: APIRequestContext):
    """Сценарий 2.3: Запрос баланса в неподдерживаемой валюте"""
    response = api_context.get(
        f"/sinap/api/v2/persons/{PERSON_ID}/accounts?currency=USD"
    )
    assert response.status == 400


def test_3_1_create_payment_zero_amount(api_context: APIRequestContext):
    """Сценарий 3.1: Создание платежа с нулевой суммой"""
    payload = {
        "id": str(uuid.uuid4()),
        "sum": {"amount": 0.00, "currency": "643"},
        "fields": {"account": f"+{PERSON_ID}"},
    }
    response = api_context.post(
        "/sinap/api/v2/terms/99/payments", data=payload
    )
    assert response.status == 400


def test_3_2_create_payment_huge_amount(api_context: APIRequestContext):
    """Сценарий 3.2: Превышение лимита суммы операции"""
    payload = {
        "id": str(uuid.uuid4()),
        "sum": {"amount": 9999999.00, "currency": "643"},
        "fields": {"account": f"+{PERSON_ID}"},
    }
    response = api_context.post(
        "/sinap/api/v2/terms/99/payments", data=payload
    )
    assert response.status == 400


def test_3_3_create_payment_empty_body(api_context: APIRequestContext):
    """Сценарий 3.3: Пустое тело запроса"""
    response = api_context.post("/sinap/api/v2/terms/99/payments", data={})
    assert response.status == 400


def test_4_1_verify_status_not_found(api_context: APIRequestContext):
    """Сценарий 4.1: Поиск несуществующего платежа"""
    response = api_context.get(
        "/sinap/api/v2/payments/99999999-9999-9999-9999-999999999999/status"
    )
    assert response.status == 404


def test_4_2_verify_status_invalid_format_id(api_context: APIRequestContext):
    """Сценарий 4.2: Поиск статуса с коротким текстовым ID"""
    response = api_context.get("/sinap/api/v2/payments/short_id/status")
    assert response.status == 400


def test_4_3_verify_status_rejected_payment(api_context: APIRequestContext):
    """Сценарий 4.3: Платёж отклонён процессингом (REJECTED)"""
    response = api_context.get("/sinap/api/v2/payments/rejected_id/status")
    assert response.status == 200
    assert response.json()["status"] == "REJECTED"
