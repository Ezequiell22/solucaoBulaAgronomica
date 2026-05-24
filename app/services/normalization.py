import re
from slugify import slugify
from typing import Optional

class NormalizationService:
    @staticmethod
    def normalize_string(text: Optional[str]) -> Optional[str]:
        if not text:
            return None
        # Basic cleanup: trim, lowercase, remove extra spaces
        return " ".join(text.strip().lower().split())

    @staticmethod
    def normalize_cultura(cultura: Optional[str]) -> Optional[str]:
        if not cultura:
            return None
        # Example: "Soja (Glycine max)" -> "soja"
        normalized = NormalizationService.normalize_string(cultura)
        # Remove anything in parentheses
        normalized = re.sub(r'\(.*?\)', '', normalized).strip()
        return normalized

    @staticmethod
    def normalize_unit(unidade: Optional[str]) -> Optional[str]:
        if not unidade:
            return None
        normalized = NormalizationService.normalize_string(unidade)
        # Synonyms
        mapping = {
            "ml/ha": "ml/ha",
            "mililitros por hectare": "ml/ha",
            "l/ha": "l/ha",
            "litros por hectare": "l/ha",
            "g/ha": "g/ha",
            "gramas por hectare": "g/ha",
            "kg/ha": "kg/ha",
            "quilogramas por hectare": "kg/ha",
        }
        return mapping.get(normalized, normalized)

    @staticmethod
    def parse_dose(dose_str: Optional[str]) -> Optional[float]:
        if not dose_str:
            return None
        # Extract the first number found in the string
        match = re.search(r'(\d+[.,]?\d*)', dose_str)
        if match:
            try:
                return float(match.group(1).replace(',', '.'))
            except ValueError:
                return None
        return None
