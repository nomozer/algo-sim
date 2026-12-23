/** How long a request that a loading message waits for may stay unanswered. */
export const LOAD_TIMEOUT_MS = 15_000;

/** The signal for such a request: it ends with `signal`, or after `LOAD_TIMEOUT_MS`, so a server that never answers
 *  shows the same error and retry as a server that cannot be reached. */
export function loadSignal(signal?: AbortSignal): AbortSignal | undefined {
  const timeout = AbortSignal.timeout?.(LOAD_TIMEOUT_MS);
  return signal && timeout ? (AbortSignal.any?.([signal, timeout]) ?? signal) : (signal ?? timeout);
}
