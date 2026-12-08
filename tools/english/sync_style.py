"""Общее оформление курсов: переносит стили Python-курса (index.html) в страницу английского (public/english.html).

Курсы выглядят одинаково: шапка с уровнем и серией, нижняя панель, окна, календарь серии, карта и блок
«design: graphite» — одни и те же правила. Они лежат в english.html между метками «>>> стили Python-курса» и
«<<< стили Python-курса» (и значки — между такими же метками в спрайте) и обновляются только этим скриптом.

python3 tools/english/sync_style.py           перенести заново
python3 tools/english/sync_style.py --check   только проверить (код выхода 1, если стили разошлись)
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
INDEX = ROOT / "index.html"
PAGE = ROOT / "public" / "english.html"
CSS_OPEN = "/* >>> стили Python-курса (index.html): переносит python3 tools/english/sync_style.py — здесь не править */"
CSS_CLOSE = "/* <<< стили Python-курса */"
SVG_OPEN = "<!-- >>> значки Python-курса (index.html) -->"
SVG_CLOSE = "<!-- <<< значки Python-курса -->"
ICONS = ["i-sun", "i-moon", "i-sliders", "i-x", "i-right", "i-pin", "i-swords", "i-crown", "i-flag", "i-target", "i-book",
         "i-w1", "i-w2", "i-w3", "i-w4", "i-w5", "i-w6"]


def shared(index: list[str]) -> tuple[list[str], list[str]]:
    """Правила и значки из index.html, которые нужны странице английского, — в порядке index.html."""
    def block(first: str, last: str) -> list[str]:
        a = next(i for i, l in enumerate(index) if l.startswith(first))
        b = next(i for i in range(a, len(index)) if index[i].startswith(last))
        return index[a:b + 1]

    def line(prefix: str) -> str:
        return next(l for l in index if l.startswith(prefix))

    vars_start = index.index(":root{")
    dark = next(i for i in range(vars_start, len(index)) if index[i].startswith(':root[data-theme="dark"]{'))
    vars_end = next(i for i in range(dark, len(index)) if index[i] == "}")
    g_start = next(i for i, l in enumerate(index) if l.startswith("/* ---------- design: graphite"))
    css = [
        line(":root{padding-top:"),
        *index[vars_start:vars_end + 1],                                     # переменные: светлая и тёмные темы
        *[l for l in index[:300] if l.startswith(".icon-btn")][:3],          # круглые кнопки
        *block("/* ---------- HUD ---------- */", "@media (max-width:360px){.lvl-info small .num"),  # шапка, нижняя панель
        line("@media (max-width:440px){.hud-stats:has(.acct)"),              # узкие телефоны
        *block("dialog{padding:0;", ".sheet .band{"),                        # окна
        *block("button.streak{cursor:pointer}", "@media (max-width:440px){.sk-stats"),  # календарь серии
        *block(".rm-legend{display:flex", ".rm-legend .d{background"),       # легенда карты
        *block(".rtv{--rt-topic-bg:#FFE34D", "  .rt-topic{justify-self:center;width:min(var(--rt-tw),100%)}"), "}",  # карта
        *index[g_start:index.index("</style>", g_start)],                    # design: graphite — последним
    ]
    svg = []
    for sid in ICONS:
        svg.append(next(l for l in index if l.startswith(f'<symbol id="{sid}"')))
    return css, svg


def replace_between(text: str, start: str, end: str, body: list[str]) -> str:
    a, b = text.index(start), text.index(end)
    return text[:a + len(start)] + "\n" + "\n".join(body) + "\n" + text[b:]


def main() -> None:
    index = INDEX.read_text(encoding="utf-8").splitlines()
    page = PAGE.read_text(encoding="utf-8")
    css, svg = shared(index)
    new = replace_between(page, CSS_OPEN, CSS_CLOSE, css)
    new = replace_between(new, SVG_OPEN, SVG_CLOSE, svg)
    if "--check" in sys.argv:
        if new != page:
            print("стили английского разошлись с index.html: запусти python3 tools/english/sync_style.py")
            raise SystemExit(1)
        print("стили английского совпадают с index.html")
        return
    if new == page:
        print("english.html: стили уже совпадают с index.html")
        return
    PAGE.write_text(new, encoding="utf-8")
    print(f"english.html: перенесено {len(css)} строк стилей и {len(svg)} значков из index.html")


if __name__ == "__main__":
    main()
