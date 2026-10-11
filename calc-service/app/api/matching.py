"""
Kundali matching API routes.
Computes Ashtakoota compatibility score (36 Gunas) for prospective couples.
"""
from fastapi import APIRouter
from app.schemas.matching import MatchingRequest, MatchingResponse

router = APIRouter()

# TODO: Connect route to core.ashtakoota for Varna, Vashya, Tara, Yoni, Graha Maitri, Gana, Bhakoot, Nadi

@router.post("/v1/matching", response_model=MatchingResponse)
def calculate_matching(request: MatchingRequest):
    """
    Computes Ashtakoota compatibility analysis between two birth charts.
    """
    # TODO: Connect with core.ashtakoota
    return MatchingResponse(
        total_points=36.0,
        obtained_points=28.0,
        kootas=[],
        verdict="Favorable"
    )
