import json
from pathlib import Path

import pytest

from rs_task.rs import RS, InvalidLength, InvalidParams, InvalidSymbol, TooManyErrors

VECTORS = json.loads((Path(__file__).parent / "test_vectors.json").read_text())["vectors"]
BY_NAME = {v["name"]: v for v in VECTORS}

rs = RS()

# таблица 1: коэффициенты g(x) от x^32 до x^0
GEN = [0x01, 0x74, 0x40, 0x34, 0xAE, 0x36, 0x7E, 0x10,
       0xC2, 0xA2, 0x21, 0x21, 0x9D, 0xB0, 0xC5, 0xE1,
       0x0C, 0x3B, 0x37, 0xFD, 0xE4, 0x94, 0x2F, 0xB3,
       0xB9, 0x18, 0x8A, 0xFD, 0x14, 0x8E, 0x37, 0xAC, 0x58]


def h(s):
    return list(bytes.fromhex(s))


def test_params():
    assert (rs.n, rs.k, rs.nsym, rs.t) == (255, 223, 32, 16)


def test_generator_polynomial():
    assert rs.gen == GEN


@pytest.mark.parametrize("n, k", [(100, 50), (255, 0), (255, 254), (255, 300)])
def test_invalid_params(n, k):
    with pytest.raises(InvalidParams):
        RS(n, k)


@pytest.mark.parametrize("vector", VECTORS, ids=lambda v: v["name"])
def test_encode_matches_vector(vector):
    assert rs.encode(h(vector["message_hex"])) == h(vector["codeword_hex"])


@pytest.mark.parametrize("vector", VECTORS, ids=lambda v: v["name"])
def test_syndromes_match_vector(vector):
    expected = [int(s, 16) for s in vector["syndromes_hex"]]
    assert rs.syndromes(h(vector["received_hex"])) == expected


@pytest.mark.parametrize("vector", VECTORS, ids=lambda v: v["name"])
def test_decode_vectors(vector):
    codeword, positions = rs.decode(h(vector["received_hex"]))
    assert codeword == h(vector["expected_codeword_hex"])
    assert codeword[:rs.k] == h(vector["expected_message_hex"])
    assert positions == vector["error_positions"]


def test_systematic():
    message = list(range(223))
    assert rs.encode(message)[:223] == message


def test_single_error_everywhere():
    codeword = h(BY_NAME["no_errors"]["codeword_hex"])
    for pos in (0, 100, 222, 223, 254):  # информационная и проверочная части
        received = list(codeword)
        received[pos] ^= 0xFF
        fixed, positions = rs.decode(received)
        assert fixed == codeword
        assert positions == [pos]


def test_errors_in_parity_part():
    codeword = h(BY_NAME["no_errors"]["codeword_hex"])
    received = list(codeword)
    for pos in range(239, 255):  # 16 ошибок в проверочных символах
        received[pos] ^= 0x3C
    assert rs.decode(received)[0] == codeword


def test_too_many_errors():
    codeword = h(BY_NAME["no_errors"]["codeword_hex"])
    received = list(codeword)
    for pos in range(17):  # t + 1 ошибок
        received[pos] ^= 0x55
    with pytest.raises(TooManyErrors):
        rs.decode(received)


def test_many_more_errors():
    codeword = h(BY_NAME["no_errors"]["codeword_hex"])
    received = [x ^ 0xA7 for x in codeword]  # испорчены все символы
    with pytest.raises(TooManyErrors):
        rs.decode(received)


def test_wrong_length():
    with pytest.raises(InvalidLength):
        rs.encode([0] * 222)
    with pytest.raises(InvalidLength):
        rs.decode([0] * 254)


def test_symbol_out_of_range():
    with pytest.raises(InvalidSymbol):
        rs.encode([256] + [0] * 222)
    with pytest.raises(InvalidSymbol):
        rs.decode([-1] + [0] * 254)
