declare const __AXO_DEV_DIAGNOSTICS__: boolean | undefined;

export const DEV_DIAGNOSTICS_ENABLED: boolean =
  typeof __AXO_DEV_DIAGNOSTICS__ === "boolean"
    ? __AXO_DEV_DIAGNOSTICS__
    : (() => {
        try {
          return (
            import.meta.env?.DEV === true ||
            import.meta.env?.VITE_ENABLE_TEST_HOOKS === "1"
          );
        } catch {
          return false;
        }
      })();
