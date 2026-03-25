export type AnnotationType = "comment" | "flag" | "approve_section";

export interface Annotation {
  id: string;
  report_id: string;
  section_id: string | null;
  created_by: string;
  annotation_type: AnnotationType;
  content: string;
  resolved: boolean;
  selected_text: string | null;
  char_start: number | null;
  char_end: number | null;
  created_at: string;
}

export interface CreateAnnotation {
  section_id?: string;
  annotation_type: AnnotationType;
  content: string;
  selected_text?: string;
  char_start?: number;
  char_end?: number;
}
