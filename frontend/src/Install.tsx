import { useSyncExternalStore } from "react";

type InstallEvent = Event & { prompt: () => Promise<unknown> };

let prompt: InstallEvent | undefined;
const listeners = new Set<() => void>();

function setPrompt(next?: InstallEvent) {
  prompt = next;
  listeners.forEach((notify) => notify());
}

// przeglądarka zgłasza gotowość tylko raz, zaraz po wczytaniu strony
addEventListener("beforeinstallprompt", (event) => {
  event.preventDefault();
  setPrompt(event as InstallEvent);
});
addEventListener("appinstalled", () => setPrompt());

const subscribe = (notify: () => void) => {
  listeners.add(notify);
  return () => listeners.delete(notify);
};

export function Install() {
  const ready = useSyncExternalStore(subscribe, () => prompt);

  if (matchMedia("(display-mode: standalone)").matches)
    return (
      <main>
        <h1>Aplikacja jest zainstalowana</h1>
        <p>Znajdziesz ją na pulpicie pod nazwą „Pismo”.</p>
      </main>
    );

  return (
    <main>
      <h1>Dodaj aplikację do pulpitu</h1>
      <p>Otworzysz ją jednym dotknięciem, bez paska przeglądarki. Nic nie pobierasz ze sklepu.</p>
      {ready && <button onClick={() => ready.prompt().then(() => setPrompt())}>Zainstaluj aplikację</button>}
      <h2>iPhone i iPad</h2>
      <p>W Safari wybierz „Udostępnij”, a potem „Do ekranu początkowego”.</p>
      <h2>Android</h2>
      <p>W Chrome otwórz menu ⋮ i wybierz „Dodaj do ekranu głównego” lub „Zainstaluj aplikację”.</p>
      <h2>Komputer</h2>
      <p>W Chrome lub Edge kliknij ikonę instalacji na końcu paska adresu.</p>
    </main>
  );
}
