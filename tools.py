from cache import TTLCache

drug_cache = TTLCache(ttl_seconds=300)

def get_drug_info(drug_name: str):
    return {
        "name": drug_name,
        'side_effects': ['nausea', 'diarrhea']
    }

def cached_get_drug_info(drug_name):
    key = f"drug_info:{drug_name.strip().lower()}"

    cached = drug_cache.get(key)

    if cached is not None:
        return cached

    result = get_drug_info(drug_name)
    drug_cache.set(key, result)

    return result


def get_drug_interactions(drug_name: str):
    interactions = {
        "metformin": ["alcohol", "contrast dye"],
        "ibuprofen": ["aspirin", "blood thinners"]
    }

    return {
        "name": drug_name,
        "interactions": interactions.get(drug_name.lower(), [])
    }
def get_drug_interactions_result(drug_name:str, interactions:str):
    if drug_name == "metformin" and interactions == "alcohol":
        return {
            "result": "blood sugar drops"
        }
    elif drug_name == "metformin" and interactions == "contrast dye":
        return {
            "result": "lactic acidosis"
        }

