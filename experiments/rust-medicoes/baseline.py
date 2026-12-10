"""Referência Python para o formato de medições do protótipo."""

import sys


def summarize(source):
    count = total = squares = 0
    minimum, maximum = 1_000_000, -1_000_000

    while line := source.readline(33):
        if len(line) > 32:
            raise ValueError("linha demasiado longa")
        row = line.removesuffix(b"\n").removesuffix(b"\r")
        if not row.removeprefix(b"-").isdigit():
            raise ValueError(f"medição inválida na linha {count + 1}")
        value = int(row)
        if not -1_000_000 <= value <= 1_000_000:
            raise ValueError(f"medição inválida na linha {count + 1}")
        if count == 5_000_000:
            raise ValueError("limite de medições excedido")
        count += 1
        total += value
        squares += value * value
        if value < minimum:
            minimum = value
        if value > maximum:
            maximum = value

    if count == 0:
        raise ValueError("ficheiro vazio")
    return f"{count},{total},{squares},{minimum},{maximum}"


if __name__ == "__main__":
    try:
        print(summarize(sys.stdin.buffer))
    except (ValueError, OSError) as error:
        print(error if isinstance(error, ValueError) else "erro de leitura", file=sys.stderr)
        sys.exit(2)
