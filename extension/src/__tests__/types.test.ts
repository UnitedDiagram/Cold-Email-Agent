import { describe, it, expect } from "vitest";
import type { LinkedInProfile, Experience, Education } from "../shared/types";

describe("Type contracts", () => {
  it("LinkedInProfile has correct shape", () => {
    const profile: LinkedInProfile = {
      profile_url: "https://www.linkedin.com/in/test",
      full_name: "Test User",
      headline: "Engineer",
      location: "NYC",
      about: "About me",
      current_company: "Corp",
      current_title: "Engineer",
      experience: [],
      education: [],
      skills: ["TypeScript"],
    };

    expect(profile.full_name).toBe("Test User");
    expect(profile.skills).toHaveLength(1);
  });

  it("Experience has correct shape", () => {
    const exp: Experience = {
      title: "Engineer",
      company: "Corp",
      duration: "2 years",
      location: "NYC",
      description: "Did things",
    };

    expect(exp.title).toBe("Engineer");
  });

  it("Education has correct shape", () => {
    const edu: Education = {
      institution: "MIT",
      degree: "BS",
      field_of_study: "CS",
      years: "2020",
    };

    expect(edu.institution).toBe("MIT");
  });
});
