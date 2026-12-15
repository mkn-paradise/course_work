import random

import httpx

URL = "http://127.0.0.1:8000"


def main() -> None:
    message = list(range(223))

    # 1. кодируем
    resp = httpx.post(f"{URL}/encode", json={"message": message})
    codeword = resp.json()["codeword"]
    print("Длина кодового слова:", len(codeword))

    # 2. вносим ошибки
    received = list(codeword)
    positions = sorted(random.sample(range(255), 10))
    for p in positions:
        received[p] ^= random.randint(1, 255)
    print("Внесены ошибки в позициях:", positions)

    # 3. декодируем
    resp = httpx.post(f"{URL}/decode", json={"received": received})
    if resp.status_code != 200:
        print("Ошибка:", resp.status_code, resp.json()["detail"])
        return
    data = resp.json()
    print("Исправлено ошибок:", data["errors_corrected"])
    print("Найденные позиции:", data["error_positions"])
    print("Сообщение восстановлено:", data["message"] == message)

    # 4. слишком много ошибок (17 > t = 16)
    broken = list(codeword)
    for p in range(17):
        broken[p] ^= 0x55
    resp = httpx.post(f"{URL}/decode", json={"received": broken})
    print("17 ошибок ->", resp.status_code, resp.json()["detail"])


if __name__ == "__main__":
    main()
