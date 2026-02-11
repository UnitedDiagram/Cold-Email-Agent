from pydantic import BaseModel, Field, HttpUrl


class Experience(BaseModel):
    title: str = Field(..., min_length=1, max_length=500)
    company: str = Field(..., min_length=1, max_length=500)
    duration: str | None = Field(None, max_length=200)
    location: str | None = Field(None, max_length=300)
    description: str | None = Field(None, max_length=5000)


class Education(BaseModel):
    institution: str = Field(..., min_length=1, max_length=500)
    degree: str | None = Field(None, max_length=500)
    field_of_study: str | None = Field(None, max_length=500)
    years: str | None = Field(None, max_length=100)


class LinkedInProfile(BaseModel):
    """Scraped LinkedIn profile data sent from the Chrome extension."""

    profile_url: HttpUrl
    full_name: str = Field(..., min_length=1, max_length=300)
    headline: str | None = Field(None, max_length=1000)
    location: str | None = Field(None, max_length=300)
    about: str | None = Field(None, max_length=5000)
    current_company: str | None = Field(None, max_length=500)
    current_title: str | None = Field(None, max_length=500)
    experience: list[Experience] = Field(default_factory=list, max_length=50)
    education: list[Education] = Field(default_factory=list, max_length=20)
    skills: list[str] = Field(default_factory=list, max_length=100)


class ProfileSummary(BaseModel):
    full_name: str
    headline: str | None
    current_role: str | None
    current_company: str | None
    location: str | None
    experience_count: int
    skills_count: int
    has_about: bool


class ProfileProcessingResponse(BaseModel):
    status: str = "processed"
    profile_summary: ProfileSummary
