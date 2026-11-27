"""Waste categories: CLIP prompts plus the guidance shown to the user.

`group` keeps the notebook's Organic / Recyclable split and adds the cases that
split cannot express.
"""

CATEGORIES = [
    {
        "id": "plastic", "name": "Plastic", "icon": "🧴", "group": "Recyclable",
        "bin": "Blue bin", "color": "#2563eb",
        "prompts": ["a plastic bottle", "a plastic container thrown away", "plastic packaging waste", "a plastic bag"],
        "examples": ["bottles", "tubs", "wrappers", "bags", "straws"],
        "tips": ["Empty and rinse containers.", "Crush bottles and put the cap back on.", "Soft film and bags often need a store drop-off."],
    },
    {
        "id": "paper", "name": "Paper & cardboard", "icon": "📦", "group": "Recyclable",
        "bin": "Blue bin", "color": "#2563eb",
        "prompts": ["a cardboard box", "a stack of old newspapers", "waste paper", "a paper carton"],
        "examples": ["boxes", "newspapers", "office paper", "magazines", "envelopes"],
        "tips": ["Keep it clean and dry.", "Flatten boxes.", "Greasy pizza boxes belong with compost or general waste."],
    },
    {
        "id": "glass", "name": "Glass", "icon": "🍾", "group": "Recyclable",
        "bin": "Glass bank", "color": "#0d9488",
        "prompts": ["a glass bottle", "an empty glass jar", "broken glass"],
        "examples": ["bottles", "jars"],
        "tips": ["Rinse and remove lids.", "Wrap broken glass before binning it.", "Mirrors, bulbs and cookware are not bottle glass."],
    },
    {
        "id": "metal", "name": "Metal", "icon": "🥫", "group": "Recyclable",
        "bin": "Blue bin", "color": "#2563eb",
        "prompts": ["an aluminium drink can", "a tin food can", "scrap metal", "crumpled aluminium foil"],
        "examples": ["drink cans", "food tins", "foil", "metal lids"],
        "tips": ["Rinse food residue.", "Scrunch foil into a ball.", "Aerosols must be completely empty."],
    },
    {
        "id": "organic", "name": "Organic", "icon": "🍌", "group": "Organic",
        "bin": "Green bin", "color": "#16a34a",
        "prompts": ["food waste", "fruit and vegetable peels", "rotting food scraps", "fresh fruit", "fresh vegetables", "garden waste and dry leaves"],
        "examples": ["peels", "leftovers", "coffee grounds", "leaves", "eggshells"],
        "tips": ["Compost at home if you can.", "Remove stickers and plastic wrap.", "Do not use ordinary plastic bags as liners."],
    },
    {
        "id": "ewaste", "name": "E-waste", "icon": "🔌", "group": "Special handling",
        "bin": "E-waste drop-off", "color": "#7c3aed",
        "prompts": ["a broken mobile phone", "electronic waste", "an old computer circuit board", "tangled electric cables"],
        "examples": ["phones", "chargers", "cables", "circuit boards", "small appliances"],
        "tips": ["Never put electronics in household bins.", "Wipe personal data first.", "Use a retailer take-back or collection centre."],
    },
    {
        "id": "hazardous", "name": "Hazardous", "icon": "☣️", "group": "Special handling",
        "bin": "Hazardous waste site", "color": "#dc2626",
        "prompts": ["used batteries", "a medical syringe", "a can of toxic chemicals", "a paint tin", "expired medicine pills"],
        "examples": ["batteries", "paint", "chemicals", "medicines", "syringes"],
        "tips": ["Keep separate from all other waste.", "Leave in original containers.", "Take to a licensed collection point."],
    },
    {
        "id": "textile", "name": "Textile", "icon": "👕", "group": "Reuse",
        "bin": "Textile bank", "color": "#db2777",
        "prompts": ["old clothes", "a pile of fabric and textiles", "worn out shoes", "curtains"],
        "examples": ["clothes", "shoes", "linen", "curtains"],
        "tips": ["Donate anything still usable.", "Wash and dry before dropping off.", "Torn fabric can often still be recycled."],
    },
    {
        "id": "general", "name": "General waste", "icon": "🗑️", "group": "Landfill",
        "bin": "Black bin", "color": "#4b5563",
        "prompts": ["a cigarette butt", "a used diaper", "a dirty disposable face mask", "mixed non-recyclable trash"],
        "examples": ["nappies", "cigarette butts", "masks", "mixed rubbish"],
        "tips": ["Bag it securely.", "Check first whether any part can be separated and recycled."],
    },
]

# Catch-all so that photos of people, rooms or scenery are not forced into a bin.
NOT_WASTE = {
    "id": "unknown", "name": "Not recognised as waste", "icon": "❓", "group": "Unknown",
    "bin": "No bin suggested", "color": "#a16207",
    "prompts": ["a photo of a person", "a photo of a room interior", "a landscape photo", "a photo of an animal", "a screenshot of text"],
    "examples": [],
    "tips": ["Photograph one item, close up, against a plain background."],
}

ALL = CATEGORIES + [NOT_WASTE]
BY_ID = {c["id"]: c for c in ALL}


def public(category):
    return {k: v for k, v in category.items() if k != "prompts"}
