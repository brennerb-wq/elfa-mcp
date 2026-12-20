"""Catalog layer. `CatalogProvider` is the seam for live data (API, feed, scraper)."""
from __future__ import annotations

from typing import Protocol

from .baseline_data import FINISH_ROWS, FINISH_SOURCE, PRODUCTS
from .models import Category, Finish, Product, System


class CatalogProvider(Protocol):
    def search(self, query: str, system: System | None, category: Category | None, limit: int) -> list[Product]: ...
    def get(self, sku: str) -> Product | None: ...
    def find(self, system: System, category: Category, subtype: str | None = None,
             width_in: float | None = None, depth_in: float | None = None,
             height_in: float | None = None) -> Product | None: ...
    def list_by(self, system: System, category: Category) -> list[Product]: ...
    def list_finishes(self, system: System | None = None) -> list[Finish]: ...
    def get_finish(self, system: System, role: str, name: str) -> Finish | None: ...


class BaselineCatalog:
    """In-memory catalog from published Container Store price guides (see baseline_data)."""

    def __init__(self) -> None:
        self._items = list(PRODUCTS)
        self._finishes = [Finish(system=System(s), role=r, name=n, color_hex=hx, texture_kind=tk,
                                 material=m, texture_description=d, care=c, source=FINISH_SOURCE)
                          for s, r, n, hx, tk, m, d, c in FINISH_ROWS]

    def search(self, query, system, category, limit):
        q = (query or "").lower().strip()
        out = [p for p in self._items
               if (system is None or p.system == system) and (category is None or p.category == category)
               and (not q or q in p.name.lower() or any(q in s for s in p.skus.values()))]
        return out[:limit]

    def get(self, sku):
        return next((p for p in self._items if sku in p.skus.values()), None)

    def find(self, system, category, subtype=None, width_in=None, depth_in=None, height_in=None):
        for p in self._items:
            if p.system != system or p.category != category:
                continue
            if subtype is not None and p.subtype != subtype:
                continue
            if width_in is not None and p.width_in != width_in:
                continue
            if depth_in is not None and p.depth_in != depth_in:
                continue
            if height_in is not None and p.height_in != height_in:
                continue
            return p
        return None

    def list_by(self, system, category):
        return [p for p in self._items if p.system == system and p.category == category]

    def list_finishes(self, system=None):
        return [f for f in self._finishes if system is None or f.system == system]

    def get_finish(self, system, role, name):
        return next((f for f in self._finishes
                     if f.system == system and f.role == role and f.name == name), None)
