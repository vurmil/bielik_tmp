import { useEffect } from "react";

const LIMIT_MS = 15 * 60_000;

/** Nie pozwala zgasnąć ekranowi, z którego ktoś przepisuje tekst. */
export function useAwake(active: boolean) {
  useEffect(() => {
    if (!active) return;
    let lock: WakeLockSentinel | undefined;
    let stopped = false;
    const request = async () => {
      if (stopped || document.visibilityState !== "visible") return;
      const next = await navigator.wakeLock?.request("screen").catch(() => undefined);
      if (stopped) void next?.release();
      else lock = next;
    };
    const stop = () => {
      stopped = true;
      void lock?.release();
    };
    void request();
    document.addEventListener("visibilitychange", request); // przeglądarka zwalnia blokadę w tle
    const timer = setTimeout(stop, LIMIT_MS);
    return () => {
      stop();
      clearTimeout(timer);
      document.removeEventListener("visibilitychange", request);
    };
  }, [active]);
}
