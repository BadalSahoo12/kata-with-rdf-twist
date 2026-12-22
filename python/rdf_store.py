# -*- coding: utf-8 -*-
"""
RDF Store for Gilded Rose inventory management.

This module provides utilities for converting Items to/from RDF representation
and performing quality updates using RDF/SPARQL operations.
"""
from __future__ import annotations

import os
from typing import Any

from rdflib import Graph, Namespace, Literal, URIRef
from rdflib.namespace import RDF, XSD

# Define namespace for Gilded Rose ontology
GR = Namespace("http://example.org/gilded-rose#")

SPARQL_PREFIXES = """
    PREFIX gr: <http://example.org/gilded-rose#>
    PREFIX rdf: <http://www.w3.org/1999/02/22-rdf-syntax-ns#>
    PREFIX xsd: <http://www.w3.org/2001/XMLSchema#>
"""

class RDFItemStore:
    """
    Manages items as RDF triples and provides methods for quality updates.
    Uses a hydrid approach:
    - SPARQL SELECT to query item data from the graph
    - Python to compute business logic (readable, testable)
    - graph.set() to persist updated values back into the RDF graph
    """

    _schema_triples: list[tuple[Any, Any, Any]] | None = None

    def __init__(self):
        """Initialize the RDF graph and load schema."""
        self.graph = Graph()
        self.graph.bind("gr", GR)
        self._load_schema()

    def _load_schema(self):
        """Load the RDF schema, parsing the file only on first use."""
        if RDFItemStore._schema_triples is None:
            schema_graph = Graph()
            schema_path = os.path.join(os.path.dirname(__file__), "schema.ttl")
            schema_graph.parse(schema_path, format="turtle")
            RDFItemStore._schema_triples = list(schema_graph)

        for triple in RDFItemStore._schema_triples:
            self.graph.add(triple)

    def item_to_rdf(self, item: Any, item_id: int) -> URIRef:
        """
        Convert an Item object to RDF triples and add to graph.

        Args:
            item: The Item object to convert
            item_id: Unique identifier for the item

        Returns:
            URIRef: The URI of the created item resource
        """
        item_uri: URIRef = GR[f"item_{item_id}"]

        self.graph.add((item_uri, RDF.type, GR.Item))
        self.graph.add((item_uri, GR.name, Literal(item.name, datatype=XSD.string)))
        self.graph.add((item_uri, GR.sellIn, Literal(item.sell_in, datatype=XSD.integer)))
        self.graph.add((item_uri, GR.quality, Literal(item.quality, datatype=XSD.integer)))
        self.graph.add((item_uri, GR.itemType, self._determine_item_type(item.name)))

        return item_uri

    def rdf_to_item(self, item_uri: URIRef, item: Any) -> None:
        """
        Update an Item object with values from RDF graph.

        Args:
            item_uri: The URI of the item in the RDF graph
            item: The Item object to update
        """
        sell_in = self.graph.value(item_uri, GR.sellIn)
        quality = self.graph.value(item_uri, GR.quality)

        if sell_in is not None:
            item.sell_in = int(sell_in)

        if quality is not None:
            item.quality = int(quality)

    def update_quality(self) -> None:
        """
        Update quality and sellIn values for all items in the graph.

        TODO: Implement the business logic using RDF operations
        You can use:
        - SPARQL UPDATE queries
        - Python iteration over graph triples
        - A combination of both

        Remember the rules from GildedRoseRequirements.md:
        - Normal items: quality decreases by 1 (by 2 after sell date)
        - Aged Brie: quality increases
        - Sulfuras: never changes
        - Backstage passes: complex quality increase, drops to 0 after concert
        - Conjured: quality decreases by 2 (by 4 after sell date)
        - Quality bounds: 0 <= quality <= 50 (except Sulfuras at 80)
        """
        query = (
            SPARQL_PREFIXES
            + """
            SELECT ?item ?itemType ?sellIn ?quality WHERE {
                ?item rdf:type gr:Item ;
                    gr:itemType ?itemType ;
                    gr:sellIn ?sellIn ;
                    gr:quality ?quality .
            }
            """
        )

        results = list(self.graph.query(query))

        for row in results:
            item_uri: URIRef = row.item
            item_type: URIRef = row.itemType
            sell_in: int = int(row.sellIn)
            quality: int = int(row.quality)

            if item_type == GR.Sulfuras:
                continue

            new_sell_in: int = sell_in - 1
            new_quality: int = self._compute_quality(
                item_type,
                sell_in,
                new_sell_in,
                quality,
            )

            new_quality = max(0, min(50, new_quality))

            self.graph.set((item_uri, GR.sellIn, Literal(new_sell_in, datatype=XSD.integer)))
            self.graph.set((item_uri, GR.quality, Literal(new_quality, datatype=XSD.integer)))

    def _compute_quality(self, item_type: URIRef, sell_in: int, new_sell_in: int, quality: int) -> int:
        """
        Compute the new quality value based in item tyoe and sell-by status.
        """
        expired: bool = new_sell_in < 0

        if item_type == GR.AgedBrie:
            return quality + (2 if expired else 1)

        if item_type == GR.BackstagePass:
            if expired:
                return 0
            if sell_in < 6:
                return quality + 3
            if sell_in < 11:
                return quality + 2
            return quality + 1

        if item_type == GR.ConjuredItem:
            return quality - (4 if expired else 2)

        return quality - (2 if expired else 1)

    def _determine_item_type(self, name: str) -> URIRef:
        """
        Determine the item type based on item name.

        Args:
            name: The name of the item

        Returns:
            URIRef: The item type URI
        """
        if name == "Aged Brie":
            return GR.AgedBrie

        if name == "Sulfuras, Hand of Ragnaros":
            return GR.Sulfuras

        if "Backstage" in name:
            return GR.BackstagePass

        if "Conjured" in name:
            return GR.ConjuredItem

        return GR.NormalItem

