BIN_PLASTIC = "plastic_bin"
BIN_PAPER   = "paper_bin"
BIN_METAL   = "metal_bin"
BIN_OTHER   = "other_bin"

BIN_KEYS = (BIN_PLASTIC, BIN_METAL, BIN_PAPER, BIN_OTHER)

BIN_MAPPING = {
    # ===== METAL =====
    "Aluminium foil": BIN_METAL,
    "Can": BIN_METAL,
    "Pop tab": BIN_METAL,
    "Lid": BIN_METAL,
    "Bottle cap": BIN_METAL,

    # ===== PAPER =====
    "Paper": BIN_PAPER,
    "Carton": BIN_PAPER,

    # ===== PLASTIC =====
    "Other plastic": BIN_PLASTIC,
    "Plastic bag - wrapper": BIN_PLASTIC,
    "Plastic container": BIN_PLASTIC,
    "Cup": BIN_PLASTIC,
    "Straw": BIN_PLASTIC,
    "Styrofoam piece": BIN_PLASTIC,
    "Bottle": BIN_PLASTIC,


    # ===== OTHER =====
    "Broken glass": BIN_OTHER,
    "Cigarette": BIN_OTHER,
    "Other litter": BIN_OTHER,
    "Unlabeled litter": BIN_OTHER,
}

def get_target_bin(class_name: str) -> str:
    if not class_name:
        return BIN_OTHER
    class_name = class_name.strip()
    return BIN_MAPPING.get(class_name, BIN_OTHER)