import { EmergencyQueueStore } from "./queue";
import { UnifiedOfflineQueueStore } from "./unifiedQueue";

export const emergencyStore = new EmergencyQueueStore();

export const unifiedOfflineStore = new UnifiedOfflineQueueStore();

