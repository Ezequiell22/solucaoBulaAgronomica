from openai import OpenAI
from app.core.config import settings
from app.schemas.recommendation import ExtractionSchema
import json
import structlog
import time

logger = structlog.get_logger()

class LLMService:
    def __init__(self):
        self.client = OpenAI(api_key=settings.OPENAI_API_KEY)

    async def extract_structured_data(self, text: str) -> ExtractionSchema:
        start_time = time.time()
        logger.info("llm_extraction_started", text_length=len(text))
        
        prompt = f"""
        Extract agronomic information from the following text. 
        Focus on: cultura (crop), praga (pest/disease), produto (product), dose, unidade (unit), and observacoes.
        
        Rules:
        1. DO NOT hallucinate. If information is missing, use null.
        2. DO NOT infer beyond the provided text.
        3. Output MUST be valid JSON according to the schema.
        
        Text:
        {text}
        """
        
        try:
            response = self.client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "You are a specialized agronomic data extractor. Return only JSON."},
                    {"role": "user", "content": prompt}
                ],
                response_format={"type": "json_object"},
                temperature=0
            )
            
            duration = time.time() - start_time
            content = response.choices[0].message.content
            data = json.loads(content)
            
            extraction = ExtractionSchema(**data)
            logger.info("llm_extraction_completed", 
                        duration=duration, 
                        tokens=response.usage.total_tokens if hasattr(response, 'usage') else None,
                        has_data=any(getattr(extraction, f) for f in extraction.model_fields))
            return extraction
        except Exception as e:
            logger.error("llm_extraction_failed", error=str(e), text_sample=text[:100])
            raise e

    async def generate_recommendation_text(self, data: dict) -> str:
        start_time = time.time()
        logger.info("llm_generation_started")
        
        prompt = f"""
        Generate a professional agronomic recommendation based on this structured data:
        {json.dumps(data, indent=2)}
        
        Rules:
        1. Use a professional and technical tone.
        2. DO NOT add any technical decision or change the data provided.
        3. Be concise and clear.
        """
        
        try:
            response = self.client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "You are a professional agronomist. Your job is to format data into professional text."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7
            )
            duration = time.time() - start_time
            logger.info("llm_generation_completed", duration=duration)
            return response.choices[0].message.content
        except Exception as e:
            logger.error("llm_recommendation_generation_failed", error=str(e))
            raise e
