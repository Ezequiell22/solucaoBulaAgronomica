import asyncio
from app.core.database import AsyncSessionLocal, Base, engine
from app.models.product_usage import ProductUsage
from app.models.document import Document, DocumentBlock
from app.models.recommendation import Recommendation

async def seed():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with AsyncSessionLocal() as db:
        # Sample data
        usages = [
            ProductUsage(
                produto="roundup",
                cultura="soja",
                praga="capim marmelada",
                dose_min=1.0,
                dose_max=3.0,
                unidade="l/ha",
                permitido=True
            ),
            ProductUsage(
                produto="priori xtra",
                cultura="milho",
                praga="ferrugem polissora",
                dose_min=0.3,
                dose_max=0.5,
                unidade="l/ha",
                permitido=True
            )
        ]
        
        db.add_all(usages)
        await db.commit()
        print("Database seeded successfully!")

if __name__ == "__main__":
    asyncio.run(seed())
