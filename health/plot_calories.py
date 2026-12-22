"""График калорий по дням из сводных таблиц health/питание/ГГГГ-ММ.md (по месяцам).

Столбцы — калории за день, линия — среднее за 7 дней.
Запуск: python3 health/plot_calories.py
"""
import datetime as dt
import re
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt

HERE = Path(__file__).parent
# Журнал питания разбит по месяцам: каждая сводка — в своём файле.
LOGS = sorted((HERE / "питание").glob("[0-9][0-9][0-9][0-9]-[0-9][0-9].md"))
OUT = HERE / "calories.png"

SURFACE = "#fcfcfb"
TEXT = "#0b0b0b"
TEXT2 = "#52514e"
GRID = "#e4e3df"
BAR = "#2a78d6"      # категориальный слот 1
AVG = "#eb6834"      # категориальный слот 2
BREAK_FILL = "#ecebe7"

BREAK_TARGET = 2500
BREAK_START = dt.date(2026, 12, 20)
BREAK_END = dt.date(2027, 1, 6)
PHASES = [  # (начало, конец, подпись, перерыв?)
    (dt.date(2026, 6, 12), dt.date(2026, 8, 11), "фаза 1", False),
    (dt.date(2026, 8, 12), dt.date(2026, 8, 31), "перерыв", True),
    (dt.date(2026, 9, 1), dt.date(2026, 10, 16), "фаза 2", False),
    (dt.date(2026, 10, 17), dt.date(2026, 11, 1), "перерыв", True),
    (dt.date(2026, 11, 2), dt.date(2026, 12, 19), "фаза 3", False),
    (BREAK_START, BREAK_END, "перерыв", True),
]

ROW = re.compile(r"^\| (\d\d)\.(\d\d) \([^)]*\) \|.*\| ~?(\d+)＋?\s*\|[^|]*\|$", re.M)
# «＋» после ккал — день ещё идёт или есть неизвестный вклад; берём известную часть


def load():
    days = {}
    for path in LOGS:
        # Перерыв продолжается в январе следующего года.
        year = int(path.stem[:4])
        for d, m, kcal in ROW.findall(path.read_text(encoding="utf-8")):
            days[dt.date(year, int(m), int(d))] = int(kcal)
    return sorted(days.items())


def rolling(days, window=7):
    out = []
    for i, (d, _) in enumerate(days):
        vals = [k for dd, k in days if d - dt.timedelta(days=window - 1) <= dd <= d]
        if len(vals) >= 4:
            out.append((d, sum(vals) / len(vals)))
    return out


def main():
    days = load()
    if not days:
        raise SystemExit("нет данных")
    last = days[-1][0]
    avg = rolling(days)

    fig, ax = plt.subplots(figsize=(11, 5.6), dpi=150)
    fig.patch.set_facecolor(SURFACE)
    ax.set_facecolor(SURFACE)

    for start, end, label, is_break in PHASES:
        if start > last:
            continue
        end = min(end, last)
        if is_break:
            ax.axvspan(mdates.date2num(start) - 0.5, mdates.date2num(end) + 0.5,
                       color=BREAK_FILL, zorder=0, lw=0)
        mid = start + (end - start) / 2
        ax.text(mid, 1.01, label, transform=ax.get_xaxis_transform(),
                ha="center", va="bottom", fontsize=9, color=TEXT2)
        vals = [k for d, k in days if start <= d <= end]
        if vals and not is_break:
            ax.text(mid, 0.95, f"в среднем {round(sum(vals) / len(vals)):,}".replace(",", " "),
                    transform=ax.get_xaxis_transform(), ha="center", va="top",
                    fontsize=9, color=TEXT)

    ax.bar([d for d, _ in days], [k for _, k in days], width=0.75,
           color=BAR, alpha=0.55, zorder=2, label="ккал за день")
    # линию рвём на пропусках в журнале (больше 3 дней без записей)
    segs, cur = [], []
    for d, v in avg:
        if cur and (d - cur[-1][0]).days > 3:
            segs.append(cur)
            cur = []
        cur.append((d, v))
    segs.append(cur)
    for i, seg in enumerate(segs):
        ax.plot([d for d, _ in seg], [v for _, v in seg], color=AVG, lw=2,
                zorder=3, label="среднее за 7 дней" if i == 0 else None)

    if last >= BREAK_START:
        ax.hlines(BREAK_TARGET, mdates.date2num(BREAK_START) - 0.5,
                  mdates.date2num(min(last, BREAK_END)) + 0.5, color=TEXT2, lw=2,
                  zorder=4, label=f"ориентир на перерыве с 20.12 — {BREAK_TARGET} ккал")

    ax.set_ylim(0, max(k for _, k in days) * 1.12)
    ax.set_ylabel("ккал", color=TEXT2)
    ax.xaxis.set_major_locator(mdates.WeekdayLocator(byweekday=mdates.MO, interval=2))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%d.%m"))
    plt.setp(ax.get_xticklabels(), rotation=45, ha="right")
    ax.tick_params(colors=TEXT2, labelsize=9)
    ax.grid(axis="y", color=GRID, lw=0.8, zorder=0)
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(GRID)

    ax.legend(loc="upper left", bbox_to_anchor=(0.0, 0.88), frameon=False,
              fontsize=9, labelcolor=TEXT)
    ax.set_title(f"Калории по дням (12.06 — {last:%d.%m}, {len(days)} дней)",
                 color=TEXT, fontsize=13, fontweight="bold", pad=22)

    fig.tight_layout()
    fig.savefig(OUT, facecolor=SURFACE)
    print(f"saved {OUT} ({len(days)} дней)")


if __name__ == "__main__":
    main()
