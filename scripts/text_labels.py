"""How a node's label reads inside a sentence.

A label's first capital is dropped only when its first word is listed here, so
a taxon or place name is never changed ("Sanguinaria canadensis", "Milk River").
A common noun missing from the list keeps its capital: add it. Use this for node
labels only, never for titles, agents or sites.
"""
COMMON_STARTS = frozenset("""
    Abundance Aboveground Annual Belowground Cover Cutting Decrease Density Drill
    Earthworks Fill Habitat Hand Herbicide Increase Larval Maintained Manual Mowing
    Native Planting Population Prescribed Project Protected Rate Recontour Removal
    Road Root Salinity Seed Shrub Site Soil Spot Standard Stocking Temperature
    Texture Tidal Total Water Wet Wetness
""".split())


def in_sentence(label):
    first = label.split(maxsplit=1)[0] if label else ""
    return label[:1].lower() + label[1:] if first in COMMON_STARTS else label


def measured_nodes(*sets):
    """IDs of nodes that are quantities: something reduces them, rather than prevents them."""
    result = set()
    for data in sets:
        # CAMO: an environmental variable is "a measurable aspect of ecosystem state".
        result.update(n["id"] for n in data.get("nodes") or []
                      if n.get("measured_attribute") or n.get("entity_type") == "environmental_variable")
        result.update(n["node"] for n in data.get("node_definitions") or []
                      if n.get("template", "").startswith(("attribute_", "quality_", "rate_")))
    return result


class NodeNames(dict):
    """Labels plus explicit quantity-node metadata, without guessing from names."""
    def __init__(self, *args, measured=(), **kwargs):
        super().__init__(*args, **kwargs)
        self.measured = set(measured)

