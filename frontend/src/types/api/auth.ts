import type { components } from "./api.generated";

/** A code that signs one other device in. */
export type LoginCode = components["schemas"]["LoginCodeSchema"];

/** A device that is signed in. */
export type Device = Required<components["schemas"]["DeviceSessionSchema"]> & {
  id: string;
};
