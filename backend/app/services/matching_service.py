"""
Kundali matching and relationship compatibility service.
Invokes app.engine.ashtakoota for 36 Guna scoring.
"""
from sqlalchemy.ext.asyncio import AsyncSession
from app.schemas.matching import MatchingRequest, MatchingResponse, KootaScoreDto
from app.engine.ashtakoota import calculate_ashtakoota_score

# TODO: Query bride and groom Moon positions and pass to ashtakoota engine

class MatchingService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def calculate_compatibility(self, request: MatchingRequest) -> MatchingResponse:
        """Calculates Ashtakoota compatibility analysis."""
        # TODO: Retrieve chart snapshots and run calculate_ashtakoota_score
        return MatchingResponse(
            total_points=36.0,
            obtained_points=28.0,
            kootas=[
                KootaScoreDto(name="Varna", max_points=1.0, obtained_points=1.0),
                KootaScoreDto(name="Vashya", max_points=2.0, obtained_points=2.0),
                KootaScoreDto(name="Tara", max_points=3.0, obtained_points=3.0),
                KootaScoreDto(name="Yoni", max_points=4.0, obtained_points=4.0),
                KootaScoreDto(name="Graha Maitri", max_points=5.0, obtained_points=5.0),
                KootaScoreDto(name="Gana", max_points=6.0, obtained_points=5.0),
                KootaScoreDto(name="Bhakoot", max_points=7.0, obtained_points=0.0),
                KootaScoreDto(name="Nadi", max_points=8.0, obtained_points=8.0)
            ],
            verdict="Favorable"
        )
