from rs_task.gf import GF256


class RSError(Exception):
    """Базовая ошибка кодека."""


class InvalidParams(RSError):
    """Некорректные параметры кода."""


class InvalidLength(RSError):
    """Неверная длина сообщения или слова."""


class InvalidSymbol(RSError):
    """Символ вне диапазона поля."""


class TooManyErrors(RSError):
    """Ошибок больше исправляющей способности."""


class RS:
    """Код Рида-Соломона RS(n, k) над GF(2^8), первый корень alpha^b."""

    def __init__(self, n: int = 255, k: int = 223, b: int = 0) -> None:
        if n != 255:
            raise InvalidParams("n должно быть равно 255 = 2^8 - 1")
        if not 1 <= k <= n - 2:
            raise InvalidParams("k должно удовлетворять условию 1 <= k <= n - 2")
        self.field = GF256()
        self.n = n
        self.k = k
        self.b = b
        self.nsym = n - k          # число проверочных символов
        self.t = self.nsym // 2    # исправляющая способность
        roots = [self.field.pow(2, b + i) for i in range(self.nsym)]
        self.gen = self.field.poly_from_roots(roots)

    # проверки

    def _check(self, word: list[int], length: int, name: str) -> None:
        if len(word) != length:
            raise InvalidLength(
                f"{name}: ожидается {length} символов, получено {len(word)}"
            )
        for x in word:
            if not isinstance(x, int) or not 0 <= x <= 255:
                raise InvalidSymbol(f"{name}: символ {x!r} вне диапазона 0..255")

    # кодирование 

    def encode(self, message: list[int]) -> list[int]:
        """Систематическое кодирование: сообщение + остаток от деления на g(x)."""
        self._check(message, self.k, "сообщение")
        shifted = list(message) + [0] * self.nsym  # m(x) * x^(n-k)
        _, remainder = self.field.poly_divmod(shifted, self.gen)
        return list(message) + remainder

    # декодирование

    def syndromes(self, word: list[int]) -> list[int]:
        f = self.field
        return [f.poly_eval(word, f.pow(2, self.b + i)) for i in range(self.nsym)]

    def _berlekamp_massey(self, synd: list[int]) -> tuple[list[int], int]:
        """Многочлен локаторов Lambda (коэффициенты по возрастанию степени)."""
        f = self.field
        lam = [1]
        prev = [1]
        L = 0
        m = 1
        b = 1
        for i in range(len(synd)):
            d = synd[i]
            for j in range(1, min(L, len(lam) - 1) + 1):
                d ^= f.mul(lam[j], synd[i - j])
            if d == 0:
                m += 1
                continue
            old = lam[:]
            coef = f.div(d, b)
            need = len(prev) + m
            if len(lam) < need:
                lam = lam + [0] * (need - len(lam))
            for j, p in enumerate(prev):
                lam[j + m] ^= f.mul(coef, p)
            if 2 * L <= i:
                L = i + 1 - L
                prev = old
                b = d
                m = 1
            else:
                m += 1
        return lam, L

    def decode(self, received: list[int]) -> tuple[list[int], list[int]]:
        """Возвращает (исправленное кодовое слово, позиции ошибок)."""
        self._check(received, self.n, "принятое слово")
        f = self.field
        word = list(received)

        synd = self.syndromes(word)
        if not any(synd):
            return word, []

        # Берлекэмп-Месси
        lam, L = self._berlekamp_massey(synd)
        while len(lam) > 1 and lam[-1] == 0:
            lam.pop()
        if L > self.t or len(lam) - 1 != L:
            raise TooManyErrors(
                f"число ошибок превышает исправляющую способность t={self.t}"
            )
        lam_desc = lam[::-1]

        # Ченя: корень alpha^(-i) соответствует ошибке при x^i
        powers = [
            i for i in range(self.n)
            if f.poly_eval(lam_desc, f.exp[(f.order - i) % f.order]) == 0
        ]
        if len(powers) != L:
            raise TooManyErrors(
                f"число ошибок превышает исправляющую способность t={self.t}"
            )

        # 3. Форни: Omega = S(x) * Lambda(x) mod x^(n-k)
        omega = f.poly_mul(synd[::-1], lam_desc)[-self.nsym:]
        dlam = f.poly_deriv(lam_desc)
        for i in powers:
            x_inv = f.exp[(f.order - i) % f.order]
            denom = f.poly_eval(dlam, x_inv)
            if denom == 0:
                raise TooManyErrors("не удалось вычислить величины ошибок")
            magnitude = f.div(f.poly_eval(omega, x_inv), denom)
            magnitude = f.mul(magnitude, f.pow(2, i * (1 - self.b)))
            word[self.n - 1 - i] ^= magnitude

        # проверка: после исправления все синдромы должны быть нулевыми
        if any(self.syndromes(word)):
            raise TooManyErrors(
                f"число ошибок превышает исправляющую способность t={self.t}"
            )

        positions = sorted(self.n - 1 - i for i in powers)
        return word, positions
