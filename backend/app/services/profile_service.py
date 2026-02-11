from app.schemas.profile import LinkedInProfile, ProfileSummary


def process_profile(profile: LinkedInProfile) -> ProfileSummary:
    """Process and summarize a scraped LinkedIn profile.

    This is Phase 1 — validates and summarizes the data.
    Phase 2 will add Apollo enrichment + Claude email generation.
    """
    current_role = profile.current_title
    current_company = profile.current_company

    # If current role/company not explicitly set, infer from first experience entry
    if (not current_role or not current_company) and profile.experience:
        first_exp = profile.experience[0]
        if not current_role:
            current_role = first_exp.title
        if not current_company:
            current_company = first_exp.company

    return ProfileSummary(
        full_name=profile.full_name,
        headline=profile.headline,
        current_role=current_role,
        current_company=current_company,
        location=profile.location,
        experience_count=len(profile.experience),
        skills_count=len(profile.skills),
        has_about=bool(profile.about),
    )
