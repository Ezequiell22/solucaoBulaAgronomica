from typing import Tuple, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.product_usage import ProductUsage
from app.schemas.recommendation import ExtractionSchema
from app.services.normalization import NormalizationService
import structlog

logger = structlog.get_logger()

class ValidationService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.normalizer = NormalizationService()

    async def validate_recommendation(
        self, 
        extraction: ExtractionSchema
    ) -> Tuple[bool, Optional[str]]:
        """
        Validates an extracted recommendation against regulatory rules (ProductUsage).
        Deterministic logic only.
        """
        log = logger.bind(
            produto=extraction.produto,
            cultura=extraction.cultura,
            praga=extraction.praga
        )

        if not extraction.produto or not extraction.cultura:
            log.warning("validation_skipped_missing_fields")
            return False, "Missing product or cultura"

        norm_produto = self.normalizer.normalize_string(extraction.produto)
        norm_cultura = self.normalizer.normalize_cultura(extraction.cultura)
        
        # Query regulatory database
        query = select(ProductUsage).where(
            ProductUsage.produto == norm_produto,
            ProductUsage.cultura == norm_cultura
        )
        
        # If praga is provided, filter by it too (if we have it in DB)
        if extraction.praga:
            norm_praga = self.normalizer.normalize_string(extraction.praga)
            query = query.where(ProductUsage.praga == norm_praga)

        result = await self.db.execute(query)
        rules = result.scalars().all()

        if not rules:
            log.info("validation_failed_no_rules")
            return False, f"Product {extraction.produto} not registered for cultura {extraction.cultura}"

        # Check if any rule allows this usage
        allowed = any(r.permitido for r in rules)
        if not allowed:
            log.info("validation_failed_forbidden")
            return False, "Usage explicitly forbidden by regulatory rules"

        # Check dose if possible
        if extraction.dose:
            extracted_dose = self.normalizer.parse_dose(extraction.dose)
            if extracted_dose:
                # Find matching rule with dose constraints
                valid_dose = False
                for rule in rules:
                    if rule.dose_min is not None and rule.dose_max is not None:
                        if rule.dose_min <= extracted_dose <= rule.dose_max:
                            valid_dose = True
                            break
                    elif rule.dose_min is not None:
                        if extracted_dose >= rule.dose_min:
                            valid_dose = True
                            break
                    elif rule.dose_max is not None:
                        if extracted_dose <= rule.dose_max:
                            valid_dose = True
                            break
                    else:
                        # No dose constraint in DB, assume valid
                        valid_dose = True
                        break
                
                if not valid_dose:
                    log.info("validation_failed_dose_out_of_range", dose=extracted_dose)
                    return False, f"Dose {extracted_dose} is outside allowed range for {extraction.produto}"

        log.info("validation_success")
        return True, None

    def calculate_confidence(self, extraction: ExtractionSchema, source_type: str) -> float:
        score = 0.0
        # Completeness
        fields = ["cultura", "praga", "produto", "dose", "unidade"]
        filled = sum(1 for f in fields if getattr(extraction, f))
        score += (filled / len(fields)) * 0.6
        
        # Source type
        if source_type == "table":
            score += 0.4
        else:
            score += 0.2
            
        return min(score, 1.0)
    
    def generate_semantic_key(self, extraction: ExtractionSchema) -> str:
        parts = [
            self.normalizer.normalize_cultura(extraction.cultura) or "",
            self.normalizer.normalize_string(extraction.praga) or "",
            self.normalizer.normalize_string(extraction.produto) or "",
            str(self.normalizer.parse_dose(extraction.dose)) or ""
        ]
        return "|".join(parts)
    
    async def get_valid_options(self, cultura: str, praga: str, produto: Optional[str] = None):
        norm_cultura = self.normalizer.normalize_cultura(cultura)
        norm_praga = self.normalizer.normalize_string(praga)
        
        query = select(ProductUsage).where(
            ProductUsage.cultura == norm_cultura,
            ProductUsage.praga == norm_praga,
            ProductUsage.permitido == True
        )
        
        if produto:
            norm_produto = self.normalizer.normalize_string(produto)
            query = query.where(ProductUsage.produto == norm_produto)
            
        result = await self.db.execute(query)
        return result.scalars().all()
        
