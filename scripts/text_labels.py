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

