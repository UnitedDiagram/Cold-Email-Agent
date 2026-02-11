import type {
  LinkedInProfile,
  Experience,
  Education,
} from "../shared/types";

/**
 * Scrapes rich profile data from a LinkedIn profile page.
 * This runs in the content script context with access to the DOM.
 */
export function scrapeLinkedInProfile(): LinkedInProfile {
  const profile_url = window.location.href.split("?")[0] ?? window.location.href;
  const full_name = scrapeFullName();
  const headline = scrapeHeadline();
  const location = scrapeLocation();
  const about = scrapeAbout();
  const experience = scrapeExperience();
  const education = scrapeEducation();
  const skills = scrapeSkills();

  // Infer current role from first experience entry
  const current_title = experience[0]?.title ?? null;
  const current_company = experience[0]?.company ?? null;

  return {
    profile_url,
    full_name,
    headline,
    location,
    about,
    current_company,
    current_title,
    experience,
    education,
    skills,
  };
}

/** Extract trimmed text from an element (works in both real DOM and jsdom). */
function getText(el: HTMLElement | null | undefined): string | undefined {
  if (!el) return undefined;
  const text = el.innerText ?? el.textContent;
  return text?.trim();
}

function scrapeFullName(): string {
  const nameEl = document.querySelector<HTMLElement>(
    "h1.text-heading-xlarge"
  );
  return getText(nameEl) ?? "Unknown";
}

function scrapeHeadline(): string | null {
  const headlineEl = document.querySelector<HTMLElement>(
    ".text-body-medium.break-words"
  );
  return getText(headlineEl) ?? null;
}

function scrapeLocation(): string | null {
  const locationEl = document.querySelector<HTMLElement>(
    ".text-body-small.inline.t-black--light.break-words"
  );
  return getText(locationEl) ?? null;
}

function scrapeAbout(): string | null {
  const aboutSection = document.getElementById("about");
  if (!aboutSection) return null;

  const container = aboutSection.closest("section");
  if (!container) return null;

  const textEl = container.querySelector<HTMLElement>(
    ".display-flex.ph5.pv3 span[aria-hidden='true'], .inline-show-more-text span[aria-hidden='true']"
  );
  return getText(textEl) ?? null;
}

function scrapeExperience(): Experience[] {
  const experiences: Experience[] = [];
  const expSection = document.getElementById("experience");
  if (!expSection) return experiences;

  const container = expSection.closest("section");
  if (!container) return experiences;

  const items = container.querySelectorAll<HTMLElement>(
    ":scope > div > div > div > ul > li"
  );

  items.forEach((item) => {
    const titleEl = item.querySelector<HTMLElement>(
      "div.display-flex.align-items-center span[aria-hidden='true']"
    );
    const companyEl = item.querySelector<HTMLElement>(
      "span.t-14.t-normal span[aria-hidden='true']"
    );
    const durationEl = item.querySelector<HTMLElement>(
      "span.t-14.t-normal.t-black--light span[aria-hidden='true']"
    );

    const title = getText(titleEl);
    const company = getText(companyEl);

    if (title && company) {
      experiences.push({
        title,
        company,
        duration: getText(durationEl) ?? null,
        location: null,
        description: null,
      });
    }
  });

  return experiences;
}

function scrapeEducation(): Education[] {
  const educations: Education[] = [];
  const eduSection = document.getElementById("education");
  if (!eduSection) return educations;

  const container = eduSection.closest("section");
  if (!container) return educations;

  const items = container.querySelectorAll<HTMLElement>(
    ":scope > div > div > div > ul > li"
  );

  items.forEach((item) => {
    const spans = item.querySelectorAll<HTMLElement>(
      "span[aria-hidden='true']"
    );
    const institution = getText(spans[0]);

    if (institution) {
      educations.push({
        institution,
        degree: getText(spans[1]) ?? null,
        field_of_study: null,
        years: getText(spans[2]) ?? null,
      });
    }
  });

  return educations;
}

function scrapeSkills(): string[] {
  const skills: string[] = [];
  const skillsSection = document.getElementById("skills");
  if (!skillsSection) return skills;

  const container = skillsSection.closest("section");
  if (!container) return skills;

  const items = container.querySelectorAll<HTMLElement>(
    "span.mr1.t-bold span[aria-hidden='true']"
  );

  items.forEach((item) => {
    const skill = getText(item);
    if (skill) {
      skills.push(skill);
    }
  });

  return skills;
}
