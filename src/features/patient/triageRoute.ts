export type TriageLevel = "LOW" | "MODERATE" | "HIGH" | "EMERGENCY";
export type TriageRouteBlock = "emergency" | "urgent" | "doctors" | "watch";

export function triageRoute(level: TriageLevel | null | undefined): TriageRouteBlock {
  switch (level) {
    case "EMERGENCY":
      return "emergency";
    case "HIGH":
      return "urgent";
    case "LOW":
      return "watch";
    default:
      return "doctors";
  }
}
