import pytest
from httpx import AsyncClient

from app.schemas.profile import LinkedInProfile, ProfileSummary
from app.services.profile_service import process_profile


# --- Unit tests for profile_service ---


def _make_profile(**overrides) -> LinkedInProfile:
    defaults = {
        "profile_url": "https://www.linkedin.com/in/janedoe",
        "full_name": "Jane Doe",
        "headline": "Senior Engineer at Acme Corp",
        "location": "San Francisco, CA",
        "about": "I build things.",
        "current_company": "Acme Corp",
        "current_title": "Senior Engineer",
        "experience": [
            {
                "title": "Senior Engineer",
                "company": "Acme Corp",
                "duration": "2 years",
                "location": "San Francisco",
                "description": "Building the future.",
            },
            {
                "title": "Engineer",
                "company": "Startup Inc",
                "duration": "3 years",
                "location": None,
                "description": None,
            },
        ],
        "education": [
            {
                "institution": "MIT",
                "degree": "B.S. Computer Science",
                "field_of_study": None,
                "years": "2014-2018",
            }
        ],
        "skills": ["Python", "TypeScript", "AWS", "React"],
    }
    defaults.update(overrides)
    return LinkedInProfile(**defaults)


class TestProcessProfile:
    def test_basic_profile(self):
        profile = _make_profile()
        summary = process_profile(profile)

        assert summary.full_name == "Jane Doe"
        assert summary.headline == "Senior Engineer at Acme Corp"
        assert summary.current_role == "Senior Engineer"
        assert summary.current_company == "Acme Corp"
        assert summary.location == "San Francisco, CA"
        assert summary.experience_count == 2
        assert summary.skills_count == 4
        assert summary.has_about is True

    def test_infers_role_from_experience(self):
        profile = _make_profile(current_title=None, current_company=None)
        summary = process_profile(profile)

        assert summary.current_role == "Senior Engineer"
        assert summary.current_company == "Acme Corp"

    def test_no_experience(self):
        profile = _make_profile(
            experience=[], current_title=None, current_company=None
        )
        summary = process_profile(profile)

        assert summary.current_role is None
        assert summary.current_company is None
        assert summary.experience_count == 0

    def test_no_about(self):
        profile = _make_profile(about=None)
        summary = process_profile(profile)
        assert summary.has_about is False

    def test_empty_skills(self):
        profile = _make_profile(skills=[])
        summary = process_profile(profile)
        assert summary.skills_count == 0

    def test_summary_is_correct_type(self):
        profile = _make_profile()
        summary = process_profile(profile)
        assert isinstance(summary, ProfileSummary)


# --- API integration tests ---


class TestProfileEndpoint:
    async def test_process_profile_success(self, client: AsyncClient):
        payload = {
            "profile_url": "https://www.linkedin.com/in/johndoe",
            "full_name": "John Doe",
            "headline": "CTO at BigCo",
            "location": "New York, NY",
            "about": "Building products.",
            "current_company": "BigCo",
            "current_title": "CTO",
            "experience": [
                {
                    "title": "CTO",
                    "company": "BigCo",
                    "duration": "5 years",
                    "location": "NYC",
                    "description": "Leading eng.",
                }
            ],
            "education": [],
            "skills": ["Leadership", "Strategy"],
        }
        response = await client.post("/api/v1/profiles/process", json=payload)
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "processed"
        assert data["profile_summary"]["full_name"] == "John Doe"
        assert data["profile_summary"]["current_role"] == "CTO"
        assert data["profile_summary"]["experience_count"] == 1

    async def test_process_profile_minimal(self, client: AsyncClient):
        payload = {
            "profile_url": "https://www.linkedin.com/in/minimal",
            "full_name": "Minimal User",
        }
        response = await client.post("/api/v1/profiles/process", json=payload)
        assert response.status_code == 200
        data = response.json()
        assert data["profile_summary"]["full_name"] == "Minimal User"
        assert data["profile_summary"]["experience_count"] == 0

    async def test_process_profile_missing_name(self, client: AsyncClient):
        payload = {
            "profile_url": "https://www.linkedin.com/in/noname",
        }
        response = await client.post("/api/v1/profiles/process", json=payload)
        assert response.status_code == 422  # Validation error

    async def test_process_profile_invalid_url(self, client: AsyncClient):
        payload = {
            "profile_url": "not-a-url",
            "full_name": "Test User",
        }
        response = await client.post("/api/v1/profiles/process", json=payload)
        assert response.status_code == 422

    async def test_process_profile_name_too_long(self, client: AsyncClient):
        payload = {
            "profile_url": "https://www.linkedin.com/in/longname",
            "full_name": "A" * 301,
        }
        response = await client.post("/api/v1/profiles/process", json=payload)
        assert response.status_code == 422
