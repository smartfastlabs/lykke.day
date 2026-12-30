export type Trigger = {
  id?: string | null;
  name: string;
  description: string;
};

export type TriggerTacticsUpdate = {
  tactic_ids: string[];
};
