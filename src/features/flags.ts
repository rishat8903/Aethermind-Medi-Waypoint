export const FEATURES = {
  passwordReset: false,
  patientProfile: false,
  accessRequest: true,
  emailVerification: false,
} as const;

export const CLAIMS = {
  voice: true,
  offlineEmergency: true,
  rulesApproved: false,
  consentWordingApproved: false,
  otpIsReal: false,
} as const;
