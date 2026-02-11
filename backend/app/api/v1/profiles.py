from fastapi import APIRouter, Depends

from app.core.dependencies import get_current_user
from app.models.user import User
from app.schemas.profile import (
    LinkedInProfile,
    ProfileProcessingResponse,
)
from app.services.profile_service import process_profile

router = APIRouter()


@router.post("/process", response_model=ProfileProcessingResponse)
async def process_linkedin_profile(
    profile: LinkedInProfile,
    _user: User = Depends(get_current_user),
) -> ProfileProcessingResponse:
    """Process a scraped LinkedIn profile.

    Phase 1: Validates and summarizes the profile data.
    Phase 2: Will add Apollo enrichment + Claude email generation + Outlook draft.
    """
    summary = process_profile(profile)
    return ProfileProcessingResponse(status="processed", profile_summary=summary)
