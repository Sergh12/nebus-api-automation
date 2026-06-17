import uuid
from flask import Flask, jsonify, request

app = Flask(__name__)

# Виртуальная база данных
db_payments = {}


def is_valid_token():
    auth_header = request.headers.get("Authorization")
    if (
        not auth_header
        or "Bearer" not in auth_header
        or "mock_token_luna_nebus_2026" not in auth_header
    ):
        return False
    return True


@app.route("/payment-history/v2/persons/<person_id>/payments", methods=["GET"])
def get_payment_history(person_id):
    if not is_valid_token():
        return (
            jsonify({"error": "Unauthorized", "message": "Неверный токен"}),
            401,
        )

    start_date = request.args.get("startDate", "")
    end_date = request.args.get("endDate", "")

    if start_date > end_date and end_date != "":
        return (
            jsonify(
                {
                    "error": "Bad Request",
                    "message": "Дата начала позже даты конца",
                }
            ),
            400,
        )

    mock_response = {
        "data": [
            {
                "txnId": 11233344692,
                "status": "SUCCESS",
                "sum": {"amount": 1.00, "currency": 643},
            }
        ],
        "remRows": 0,
    }
    return jsonify(mock_response), 200


@app.route("/sinap/api/v2/persons/<person_id>/accounts", methods=["GET"])
def get_balance(person_id):

    if not is_valid_token():
        return jsonify({"error": "Unauthorized"}), 401

    if "INVALID_ID" in person_id:
        return (
            jsonify(
                {"error": "Bad Request", "message": "Неверный формат ID"}
            ),
            400,
        )

    if "currency" in request.args and request.args.get("currency") != "643":
        return (
            jsonify(
                {"error": "Bad Request", "message": "Валюта не поддерживается"}
            ),
            400,
        )

    mock_balance_response = {
        "accounts": {"balance": {"amount": 1500.50, "currency": 643}}
    }
    return jsonify(mock_balance_response), 200


@app.route("/sinap/api/v2/terms/99/payments", methods=["POST"])
def create_payment():
    if not is_valid_token():
        return jsonify({"error": "Unauthorized"}), 401

    req_data = request.get_json()
    if not req_data or len(req_data) == 0:
        return (
            jsonify(
                {
                    "error": "Bad Request",
                    "message": "Тело запроса не может быть пустым",
                }
            ),
            400,
        )

    amount = req_data.get("sum", {}).get("amount", 0)
    if amount <= 0:
        return (
            jsonify({"error": "Bad Request", "message": "Сумма меньше 0"}),
            400,
        )

    if amount > 1000000:
        return (
            jsonify(
                {
                    "error": "Bad Request",
                    "message": "Превышен лимит операции",
                }
            ),
            400,
        )

    tx_id = req_data.get("id", str(uuid.uuid4()))
    mock_payment_response = {
        "id": tx_id,
        "transaction": {"state": {"code": "ACCEPTED"}},
    }
    db_payments[tx_id] = "SUCCESS"
    return jsonify(mock_payment_response), 200


@app.route("/sinap/api/v2/payments/<transaction_id>/status", methods=["GET"])
def get_payment_status(transaction_id):
    if not is_valid_token():
        return jsonify({"error": "Unauthorized"}), 401

    if "short_id" in transaction_id:
        return (
            jsonify(
                {"error": "Bad Request", "message": "Неверный формат ID"}
            ),
            400,
        )

    if "99999999" in transaction_id:
        return (
            jsonify({"error": "Not Found", "message": "Платеж не найден"}),
            404,
        )

    if "rejected_id" in transaction_id:
        return jsonify({"id": transaction_id, "status": "REJECTED"}), 200

    status = db_payments.get(transaction_id, "SUCCESS")
    return jsonify({"id": transaction_id, "status": status}), 200


if __name__ == "__main__":
    app.run(port=5000, debug=True)
