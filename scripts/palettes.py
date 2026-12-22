"""Cobalt dashboard colours."""
THEME = "cobalt"

# Header: ground, border, titles, labels, grid, contribution line.
# Panels: ground, border, titles, labels, rules, peak, bars.
# Language inks: Python, TeX, R, Jupyter Notebook, Shell, Java, HTML.
THEMES = {
    "cobalt": {
        "light": (
            "1333C0 1333C0 FFFFFF E1E8FF 4A60C6 F7FF70",
            "F6F8FF CFD8F5 121F4E 4E5980 D9DEEB 1428A0 738FE6",
            "173BC8 818BAB 0F193D 4989E5 838F0F 405787 849119",
        ),
        "dark": (
            "122A99 2547BC FFFFFF E1E8FF 435DB7 F7FF70",
            "141B32 2D3B61 EEF3FF B1BDD9 2A385C E1F46E 6C8CF5",
            "557BF9 9199B5 E3ECFF 7EC8F7 A2B785 5668AC D6E45E",
        ),
    },
}


def palette(dark):
    values = THEMES[THEME]["dark" if dark else "light"]
    return tuple(["#" + token for token in row.split()] for row in values)
