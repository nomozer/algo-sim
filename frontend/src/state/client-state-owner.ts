export const CLIENT_STATE_OWNER_KEY = "algosim.client_owner.v1";

export type ClientStateOwnerToken = "guest" | `user:${number}`;

export function ownerTokenForUserId(
  userId: number | null | undefined,
): ClientStateOwnerToken {
  return typeof userId === "number" && Number.isInteger(userId) && userId > 0
    ? `user:${userId}`
    : "guest";
}

function defaultOwnerStorage(): Storage | null {
  try {
    if (typeof window !== "undefined" && window.localStorage) {
      return window.localStorage;
    }
  } catch {
    /* ignore blocked storage */
  }
  return null;
}

export function readClientStateOwner(
  storage: Storage | null = defaultOwnerStorage(),
): string | null {
  if (!storage) return null;
  try {
    const raw = storage.getItem(CLIENT_STATE_OWNER_KEY);
    if (!raw) return null;
    const trimmed = raw.trim();
    if (trimmed === "guest" || /^user:\d+$/.test(trimmed)) {
      return trimmed;
    }
    return "__corrupted__";
  } catch {
    return null;
  }
}

export function writeClientStateOwner(
  owner: ClientStateOwnerToken,
  storage: Storage | null = defaultOwnerStorage(),
): void {
  if (!storage) return;
  try {
    storage.setItem(CLIENT_STATE_OWNER_KEY, owner);
  } catch {
    /* ignore storage quota/security errors */
  }
}

export function clearClientStateOwner(
  storage: Storage | null = defaultOwnerStorage(),
): void {
  if (!storage) return;
  try {
    storage.removeItem(CLIENT_STATE_OWNER_KEY);
  } catch {
    /* ignore storage errors */
  }
}

export function isUserOwnerToken(owner: string | null): boolean {
  return typeof owner === "string" && /^user:\d+$/.test(owner);
}
