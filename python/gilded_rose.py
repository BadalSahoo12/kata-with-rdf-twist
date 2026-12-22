# -*- coding: utf-8 -*-

from __future__ import annotations
from rdf_store import RDFItemStore

class GildedRose(object):
    """Gilded Rose inventory management system.
    Uses an RDF-based store for all data processing and storage.
    Items are converted to RDF triples, business logic is applied via SPARQL queries and Python, then results are synced back.
    """

    def __init__(self, items: list[Item]) -> None:
        self.items = items

    def update_quality(self):
        """Update quality and sell_in for all items using RDF operations."""
        store = RDFItemStore()

        # Load items into RDF graph
        item_uris = [store.item_to_rdf(item, i) for i, item in enumerate(self.items)]

        # Apply business rules on the RDF graph
        store.update_quality()

        # Sync update values back to Item objects
        for item_uri, item in zip(item_uris, self.items, strict=False):
            store.rdf_to_item(item_uri, item)


class Item:
    def __init__(self, name: str, sell_in: int, quality: int) -> None:
        self.name = name
        self.sell_in = sell_in
        self.quality = quality

    def __repr__(self) -> str:
        return "%s, %s, %s" % (self.name, self.sell_in, self.quality)
