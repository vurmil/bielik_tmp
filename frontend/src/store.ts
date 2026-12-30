export type Sent = { id: string; at: string };

/** Pamięć przeglądarki; w trybie prywatnym może nie działać. */
export function load<T>(key: string): T | undefined {
  try {
    return JSON.parse(localStorage.getItem(key) ?? "null") ?? undefined;
  } catch {
    return undefined;
  }
}

export function save(key: string, value: unknown) {
  try {
    if (value === undefined) localStorage.removeItem(key);
    else localStorage.setItem(key, JSON.stringify(value));
  } catch {
    // bez pamięci aplikacja działa do przeładowania strony
  }
}

export const sentSamples = () => load<Sent[]>("sent") ?? [];

/** Najnowsze na początku; ponowiona wysyłka nie dodaje drugiego wpisu. */
export function rememberSent(id: string) {
  save("sent", [{ id, at: new Date().toISOString() }, ...sentSamples().filter((sample) => sample.id !== id)]);
}
