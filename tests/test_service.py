import json
from pathlib import Path

from fastapi.testclient import TestClient

from rs_task.service import app

client = TestClient(app)

VECTORS = json.loads((Path(__file__).parent / "test_vectors.json").read_text())["vectors"]
BY_NAME = {v["name"]: v for v in VECTORS}


def h(s):
    return list(bytes.fromhex(s))


def test_health():
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_encode():
    v = BY_NAME["no_errors"]
    resp = client.post("/encode", json={"message": h(v["message_hex"])})
    assert resp.status_code == 200
    assert resp.json()["codeword"] == h(v["codeword_hex"])
    assert resp.json()["codeword_hex"] == v["codeword_hex"]


def test_decode_four_errors():
    v = BY_NAME["four_errors"]
    resp = client.post("/decode", json={"received": h(v["received_hex"])})
    assert resp.status_code == 200
    data = resp.json()
    assert data["message"] == h(v["expected_message_hex"])
    assert data["codeword"] == h(v["expected_codeword_hex"])
    assert data["errors_corrected"] == 4
    assert data["error_positions"] == [0, 1, 2, 3]


def test_decode_sixteen_errors():
    v = BY_NAME["sixteen_errors"]
    resp = client.post("/decode", json={"received": h(v["received_hex"])})
    assert resp.status_code == 200
    assert resp.json()["codeword"] == h(v["expected_codeword_hex"])


def test_decode_too_many_errors():
    received = h(BY_NAME["no_errors"]["codeword_hex"])
    for pos in range(17):
        received[pos] ^= 0x55
    resp = client.post("/decode", json={"received": received})
    assert resp.status_code == 409
    assert "detail" in resp.json()


def test_wrong_length():
    resp = client.post("/encode", json={"message": [1, 2, 3]})
    assert resp.status_code == 422
    assert "detail" in resp.json()
    resp = client.post("/decode", json={"received": [0] * 10})
    assert resp.status_code == 422


def test_symbol_out_of_range():
    resp = client.post("/encode", json={"message": [256] + [0] * 222})
    assert resp.status_code == 422
    assert "detail" in resp.json()


def test_invalid_code_params():
    resp = client.post("/encode", json={"message": [0] * 223, "n": 100})
    assert resp.status_code == 422
    resp = client.post("/encode", json={"message": [0] * 223, "m": 4})
    assert resp.status_code == 422
    resp = client.post("/encode", json={"message": [0] * 223, "k": 255})
    assert resp.status_code == 422
    resp = client.post("/encode", json={"message": [0] * 200, "k": 200})
    assert resp.status_code == 422


def test_unknown_route():
    resp = client.get("/nothing")
    assert resp.status_code == 404
    assert "detail" in resp.json()
