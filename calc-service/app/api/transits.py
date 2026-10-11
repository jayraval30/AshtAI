"""
Transits calculation API routes.
Calculates active Gochara (planetary transits) over natal reference positions.
"""
from fastapi import APIRouter
from app.schemas.transits import TransitCalculationRequest, TransitCalculationResponse

router = APIRouter()

# TODO: Implement transit alignments and house activations

@router.post("/v1/transits", response_model=TransitCalculationResponse)
def calculate_transits(request: TransitCalculationRequest):
    """
    Computes current planetary transits with respect to natal Moon and Ascendant.
    """
    # TODO: Connect with core.transits
    return TransitCalculationResponse(
        transit_date=str(request.transit_date),
        active_transits=[]
    )
