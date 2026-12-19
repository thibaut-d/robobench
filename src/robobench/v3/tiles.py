"""Two constructive tilings with a shared rigid inventory."""

# Each digit is one rigid body. Digits also give the nominal assembly order.
LAYOUTS = (
    ("788999", "778896", "175666", "155544", "122344", "122333"),
    ("778899", "776889", "166659", "144455", "122435", "122333"),
)
# Same inventory and colors across both layouts, even when the order changes.
PARTS = ("IOLoTJZSt", "IOTLZtoSJ")
COLORS = {
    "I": "0.12 0.53 0.82",
    "O": "0.97 0.51 0.14",
    "o": "0.12 0.68 0.54",
    "L": "0.82 0.16 0.24",
    "J": "0.45 0.29 0.78",
    "T": "0.04 0.64 0.78",
    "t": "0.83 0.27 0.56",
    "S": "0.49 0.73 0.17",
    "Z": "0.95 0.76 0.17",
}
PITCH = 0.05
THICKNESS = 0.044
type Cells = tuple[tuple[int, int], ...]


def cells(layout: int, step: int) -> Cells:
    return tuple(
        (x, z)
        for z, row in enumerate(reversed(LAYOUTS[layout]))
        for x, digit in enumerate(row)
        if int(digit) == step
    )
