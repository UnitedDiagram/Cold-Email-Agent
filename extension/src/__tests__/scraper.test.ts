import { describe, it, expect, beforeEach } from "vitest";
import { scrapeLinkedInProfile } from "../content/scraper";

// Mock LinkedIn profile page DOM
function setupLinkedInDOM() {
  document.body.innerHTML = `
    <div>
      <h1 class="text-heading-xlarge">Jane Doe</h1>
      <div class="text-body-medium break-words">Senior Engineer at Acme Corp</div>
      <span class="text-body-small inline t-black--light break-words">San Francisco, CA</span>

      <section>
        <div id="about"></div>
        <div class="display-flex ph5 pv3">
          <span aria-hidden="true">I build scalable systems and lead teams.</span>
        </div>
      </section>

      <section>
        <div id="experience"></div>
        <div>
          <div>
            <div>
              <ul>
                <li>
                  <div class="display-flex align-items-center">
                    <span aria-hidden="true">Senior Engineer</span>
                  </div>
                  <span class="t-14 t-normal">
                    <span aria-hidden="true">Acme Corp</span>
                  </span>
                  <span class="t-14 t-normal t-black--light">
                    <span aria-hidden="true">Jan 2022 - Present · 2 yrs</span>
                  </span>
                </li>
                <li>
                  <div class="display-flex align-items-center">
                    <span aria-hidden="true">Software Engineer</span>
                  </div>
                  <span class="t-14 t-normal">
                    <span aria-hidden="true">Startup Inc</span>
                  </span>
                  <span class="t-14 t-normal t-black--light">
                    <span aria-hidden="true">2019 - 2022 · 3 yrs</span>
                  </span>
                </li>
              </ul>
            </div>
          </div>
        </div>
      </section>

      <section>
        <div id="education"></div>
        <div>
          <div>
            <div>
              <ul>
                <li>
                  <span aria-hidden="true">MIT</span>
                  <span aria-hidden="true">B.S. Computer Science</span>
                  <span aria-hidden="true">2015 - 2019</span>
                </li>
              </ul>
            </div>
          </div>
        </div>
      </section>

      <section>
        <div id="skills"></div>
        <span class="mr1 t-bold"><span aria-hidden="true">Python</span></span>
        <span class="mr1 t-bold"><span aria-hidden="true">TypeScript</span></span>
        <span class="mr1 t-bold"><span aria-hidden="true">AWS</span></span>
      </section>
    </div>
  `;
}

describe("scrapeLinkedInProfile", () => {
  beforeEach(() => {
    setupLinkedInDOM();
  });

  it("scrapes the full name", () => {
    const profile = scrapeLinkedInProfile();
    expect(profile.full_name).toBe("Jane Doe");
  });

  it("scrapes the headline", () => {
    const profile = scrapeLinkedInProfile();
    expect(profile.headline).toBe("Senior Engineer at Acme Corp");
  });

  it("scrapes the location", () => {
    const profile = scrapeLinkedInProfile();
    expect(profile.location).toBe("San Francisco, CA");
  });

  it("scrapes experience entries", () => {
    const profile = scrapeLinkedInProfile();
    expect(profile.experience.length).toBe(2);
    expect(profile.experience[0]?.title).toBe("Senior Engineer");
    expect(profile.experience[0]?.company).toBe("Acme Corp");
    expect(profile.experience[1]?.title).toBe("Software Engineer");
    expect(profile.experience[1]?.company).toBe("Startup Inc");
  });

  it("scrapes education entries", () => {
    const profile = scrapeLinkedInProfile();
    expect(profile.education.length).toBe(1);
    expect(profile.education[0]?.institution).toBe("MIT");
    expect(profile.education[0]?.degree).toBe("B.S. Computer Science");
  });

  it("scrapes skills", () => {
    const profile = scrapeLinkedInProfile();
    expect(profile.skills).toContain("Python");
    expect(profile.skills).toContain("TypeScript");
    expect(profile.skills).toContain("AWS");
  });

  it("sets current title from first experience entry", () => {
    const profile = scrapeLinkedInProfile();
    expect(profile.current_title).toBe("Senior Engineer");
    expect(profile.current_company).toBe("Acme Corp");
  });

  it("includes the profile URL", () => {
    const profile = scrapeLinkedInProfile();
    expect(profile.profile_url).toBeDefined();
  });

  it("handles missing elements gracefully", () => {
    document.body.innerHTML = `<div><h1 class="text-heading-xlarge">Solo Name</h1></div>`;
    const profile = scrapeLinkedInProfile();
    expect(profile.full_name).toBe("Solo Name");
    expect(profile.headline).toBeNull();
    expect(profile.location).toBeNull();
    expect(profile.about).toBeNull();
    expect(profile.experience).toEqual([]);
    expect(profile.education).toEqual([]);
    expect(profile.skills).toEqual([]);
  });

  it("returns 'Unknown' when name element is missing", () => {
    document.body.innerHTML = "<div></div>";
    const profile = scrapeLinkedInProfile();
    expect(profile.full_name).toBe("Unknown");
  });
});
