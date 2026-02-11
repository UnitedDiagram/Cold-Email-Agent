export interface Experience {
  title: string;
  company: string;
  duration: string | null;
  location: string | null;
  description: string | null;
}

export interface Education {
  institution: string;
  degree: string | null;
  field_of_study: string | null;
  years: string | null;
}

export interface LinkedInProfile {
  profile_url: string;
  full_name: string;
  headline: string | null;
  location: string | null;
  about: string | null;
  current_company: string | null;
  current_title: string | null;
  experience: Experience[];
  education: Education[];
  skills: string[];
}

export interface ProfileSummary {
  full_name: string;
  headline: string | null;
  current_role: string | null;
  current_company: string | null;
  location: string | null;
  experience_count: number;
  skills_count: number;
  has_about: boolean;
}

export interface ApiResponse<T> {
  status: string;
  profile_summary: T;
}

export type MessageType =
  | { type: "SCRAPE_PROFILE" }
  | { type: "PROFILE_SCRAPED"; profile: LinkedInProfile }
  | { type: "SCRAPE_ERROR"; error: string }
  | { type: "GET_AUTH_TOKEN" }
  | { type: "AUTH_TOKEN"; token: string | null };
