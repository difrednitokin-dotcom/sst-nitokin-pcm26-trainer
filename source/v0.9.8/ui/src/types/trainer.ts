export type TrainerTab = 'race' | 'time-trial' | 'team-time-trial' | 'career' | 'cdb';

export type ThemeMode = 'dark' | 'light';

export type ConnectionStatus = 'connected' | 'disconnected' | 'connecting';

export interface ConnectionState {
  status: ConnectionStatus;
  processName: string;
  pid: number | null;
  autoAttach: boolean;
  gameVersion: string;
  compatibility?: "checking"|"compatible"|"unsupported"|"unverified"|null;
  supportedBuild?: string|null;
  signatureMatched?: number;
  signatureTotal?: number;
  versionInferred?: boolean;
  staticPreview?: boolean;
}

export interface CdbFileInfo {
  fileName: string;
  filePath: string;
  sizeLabel: string;
  sizeBytes?: number;
  ridersCount: number;
  teamsCount: number;
}

export type EnergyChannelId = 'red' | 'yellow' | 'green';

export interface EnergyChannel {
  id: EnergyChannelId;
  label: string;
  subtitle: string;
  description: string;
  enabled: boolean;
  value: number;
  available?: boolean;
  active?: boolean;
  accentColor: 'red' | 'amber' | 'emerald';
}

export interface CareerState {
  form: number;
  fatigue: number;
  xp: number;
  skillPoints: number;
  autoSaveCareer: boolean;
}

export type RiderAttributeKey =
  | 'plain'
  | 'mountain'
  | 'hills'
  | 'timeTrial'
  | 'prologue'
  | 'cobbles'
  | 'sprint'
  | 'acceleration'
  | 'downhill'
  | 'fighter'
  | 'endurance'
  | 'resistance'
  | 'recovery'
  | 'potential';

export interface RiderAttributeMeta {
  key: RiderAttributeKey;
  label: string;
  shortCode: string;
  min: number;
  max: number;
}

export interface RiderProfile {
  id: string;
  name: string;
  team: string;
  age: number;
  specialty: string;
  attributes: Record<RiderAttributeKey, number>;
}

export interface TeamFinances {
  id: string;
  name: string;
  division: string;
  balance: number;
  monthlyBudget: number;
  salaryCap: number;
  currentSalaries: number;
  transferReserve: number;
  sponsorBonus: number;
  freezeExpenses: boolean;
}

export interface LogEntry {
  id: string;
  time: string;
  message: string;
  tone: 'neutral' | 'info' | 'success' | 'warning';
}
