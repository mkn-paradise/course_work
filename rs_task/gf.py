class GF256:
    """Поле GF(2^8) с примитивным многочленом 0x11D и элементом alpha = 2."""

    def __init__(self, prim_poly: int = 0x11D) -> None:
        self.size = 256
        self.order = 255  # порядок мультипликативной группы
        # exp в два раза длиннее, чтобы не брать индекс по модулю при умножении
        self.exp = [0] * (2 * self.order)
        self.log = [0] * self.size
        x = 1
        for i in range(self.order):
            self.exp[i] = x
            self.log[x] = i
            x <<= 1
            if x & self.size:
                x ^= prim_poly
        for i in range(self.order, 2 * self.order):
            self.exp[i] = self.exp[i - self.order]

    # ---------- операции в поле ----------

    def add(self, a: int, b: int) -> int:
        return a ^ b

    def sub(self, a: int, b: int) -> int:
        return a ^ b  # в характеристике 2 вычитание совпадает со сложением

    def mul(self, a: int, b: int) -> int:
        if a == 0 or b == 0:
            return 0
        return self.exp[self.log[a] + self.log[b]]

    def inv(self, a: int) -> int:
        if a == 0:
            raise ZeroDivisionError("у нуля нет обратного элемента")
        return self.exp[self.order - self.log[a]]

    def div(self, a: int, b: int) -> int:
        if b == 0:
            raise ZeroDivisionError("деление на ноль в поле")
        if a == 0:
            return 0
        return self.exp[(self.log[a] - self.log[b]) % self.order]

    def pow(self, a: int, n: int) -> int:
        if a == 0:
            if n < 0:
                raise ZeroDivisionError("ноль в отрицательной степени")
            return 1 if n == 0 else 0
        return self.exp[(self.log[a] * n) % self.order]

    # ---------- многочлены (коэффициенты по убыванию степени) ----------

    def poly_add(self, a: list[int], b: list[int]) -> list[int]:
        n = max(len(a), len(b))
        a = [0] * (n - len(a)) + list(a)
        b = [0] * (n - len(b)) + list(b)
        return [x ^ y for x, y in zip(a, b)]

    def poly_mul(self, a: list[int], b: list[int]) -> list[int]:
        res = [0] * (len(a) + len(b) - 1)
        for i, x in enumerate(a):
            for j, y in enumerate(b):
                res[i + j] ^= self.mul(x, y)
        return res

    def poly_divmod(self, a: list[int], b: list[int]) -> tuple[list[int], list[int]]:
        """Деление с остатком: возвращает (частное, остаток)."""
        if not b or b[0] == 0:
            raise ZeroDivisionError("старший коэффициент делителя равен нулю")
        a = list(a)
        if len(a) < len(b):
            return [0], a
        lead_inv = self.inv(b[0])
        for i in range(len(a) - len(b) + 1):
            if a[i] != 0:
                q = self.mul(a[i], lead_inv)
                a[i] = q  # на месте a[i] храним коэффициент частного
                for j in range(1, len(b)):
                    a[i + j] ^= self.mul(b[j], q)
        sep = len(a) - len(b) + 1
        return a[:sep], a[sep:]

    def poly_eval(self, p: list[int], x: int) -> int:
        """Значение многочлена в точке x (схема Горнера)."""
        result = 0
        for c in p:
            result = self.mul(result, x) ^ c
        return result

    def poly_deriv(self, p: list[int]) -> list[int]:
        """Формальная производная: в характеристике 2 остаются нечётные степени."""
        length = len(p)
        if length <= 1:
            return [0]
        return [p[i] if (length - 1 - i) % 2 == 1 else 0 for i in range(length - 1)]

    def poly_from_roots(self, roots: list[int]) -> list[int]:
        """Многочлен (x - r0)(x - r1)... ; минус совпадает с плюсом."""
        result = [1]
        for r in roots:
            result = self.poly_mul(result, [1, r])
        return result
