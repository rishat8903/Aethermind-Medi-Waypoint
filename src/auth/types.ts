export interface AreaHierarchy {
  id: string;
  level: "division" | "district" | "upazila";
  name_en: string;
  name_bn: string;
  division_id: string | null;
  district_id: string | null;
  upazila_id: string | null;
  label_en: string;
  label_bn: string;
}

export interface ActiveFacilityInfo {
  id: string;
  name: string;
  name_bn?: string;
  role?: string;
}

export interface UserMe {
  id: string;
  patient_id?: string | null;
  patient_area?: AreaHierarchy | null;
  practitioner_id?: string | null;
  email: string | null;
  phone: string | null;
  display_name: string;
  preferred_language: string;
  roles: string[];
  active_facility: ActiveFacilityInfo | null;
  permissions: string[];
  is_platform_admin: boolean;
}
