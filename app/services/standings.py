"""Зачёт: очки за место на этапе → место, сумма, ранжирование."""
from app.services.storage import load

# заливка ячейки: подиум цветом, остальные места — приглушённый сине-серый
_GOLD = (250, 183, 44)
_SILVER = (200, 212, 230)
_BRONZE = (186, 120, 72)
_SLATE = (90, 104, 128)


def _rgba(rgb: tuple[int, int, int], alpha: float) -> str:
    return f"rgba({rgb[0]}, {rgb[1]}, {rgb[2]}, {alpha:.2f})"


def _tint(place: int, teams: int) -> str:
    if place == 1:
        return _rgba(_GOLD, 0.40)
    if place == 2:
        return _rgba(_SILVER, 0.34)
    if place == 3:
        return _rgba(_BRONZE, 0.34)
    if teams <= 4 or place >= teams:
        return "transparent"
    # от 4-го места (0.20) к последнему (0) — шаг заметнее
    alpha = 0.20 * (teams - place) / (teams - 4)
    return _rgba(_SLATE, alpha)


def build() -> dict:
    data = load("standings.json")
    if not data:
        return {"stages": [], "rows": [], "teams_count": 0}

    stages = data["stages"]
    by_place = {points: i + 1 for i, points in enumerate(data["points_by_place"])}
    teams_count = len(data["teams"])
    podium_places = len(data["points_by_place"])

    rows = []
    for team in data["teams"]:
        cells, total, last_points = {}, 0, -1
        for stage in stages:
            points = team["results"].get(stage["id"])
            if points is None:
                cells[stage["id"]] = None
                continue
            place = by_place.get(points)
            cells[stage["id"]] = {
                "place": place,
                "points": points,
                "tint": _tint(place, podium_places) if place else "transparent",
            }
            # тай-брейк считаем по последнему завершённому этапу, а не по лучшему
            if stage.get("status") == "done":
                last_points = points
            if stage.get("counts_in_total", True):
                total += points
        rows.append({**team, "cells": cells, "total": total, "last_points": last_points})

    # тай-брейк: сумма, затем очки последнего завершённого этапа, затем имя
    rows.sort(key=lambda r: (-r["total"], -r["last_points"], r["name"]))
    for index, row in enumerate(rows, 1):
        row["rank"] = index

    return {"stages": stages, "rows": rows, "teams_count": teams_count}
