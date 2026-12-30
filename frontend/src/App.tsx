import { type ChangeEvent, useEffect, useRef, useState } from "react";
import * as api from "./api";
import { useAwake } from "./awake";
import { Infographic } from "./Infographic";
import { Install } from "./Install";
import { shrink } from "./photo";
import { load, rememberSent, save, sentSamples } from "./store";

type Photo = { blob: Blob; url: string };
type Tab = "write" | "progress" | "install" | "about";

const TABS: [Tab, string][] = [
  ["write", "Pisz"],
  ["progress", "Postęp"],
  ["install", "Instalacja"],
  ["about", "O projekcie"],
];

type Choice = { style: api.Style; length: api.Length };

const STYLES: [api.Style, string][] = [
  ["normal", "Zwykły"],
  ["funny", "Zabawny"],
  ["serious", "Poważny"],
];

const LENGTHS: [api.Length, string][] = [
  ["short", "Krótki"],
  ["medium", "Średni"],
  ["long", "Długi"],
];

const MESSAGES: Record<number, string> = {
  404: "Ten tekst wygasł. Wybierz „Losuj inny tekst” i przepisz go.",
  409: "Zasady się zmieniły. Przeczytaj je i zaakceptuj ponownie.",
  410: "Tekst zmieniono w innej karcie. Wybierz „Losuj inny tekst” i przepisz go.",
  413: "Zdjęcie jest za duże. Zrób je jeszcze raz.",
  415: "Przeglądarka nie umie otworzyć tego pliku (np. HEIC). Zrób zdjęcie w aplikacji albo wybierz JPEG lub PNG.",
  422: "Nie udało się odczytać zdjęcia. Zrób je jeszcze raz.",
  429: "Za dużo prób z Twojej sieci. Spróbuj za godzinę.",
  503: "Serwer jest chwilowo niedostępny. Spróbuj za chwilę.",
};

export function App() {
  const [tab, setTab] = useState<Tab>("write");
  const [home, setHome] = useState(false);
  return (
    <>
      <header>
        <a
          className="brand"
          href="/"
          onClick={(event) => {
            event.preventDefault(); // bez przeładowania, żeby nie zgubić zdjęcia
            setTab("write");
            setHome(true);
          }}
        >
          <svg viewBox="0 0 100 100" aria-hidden="true">
            <path d="M32 14l4 64M37 60a21 21 0 1 1 1 9" />
          </svg>
          Pismo dla Bielika
        </a>
        <nav>
          {TABS.map(([id, label]) => (
            <button key={id} aria-current={tab === id ? "page" : undefined} onClick={() => setTab(id)}>
              {label}
            </button>
          ))}
        </nav>
      </header>
      {/* ukrywamy zamiast usuwać, żeby zmiana zakładki nie gubiła zdjęcia */}
      <main hidden={tab !== "write"}>
        <Write home={home} setHome={setHome} />
      </main>
      {tab === "progress" && <Progress />}
      {tab === "install" && <Install />}
      {tab === "about" && <About />}
    </>
  );
}

function Write({ home, setHome }: { home: boolean; setHome: (home: boolean) => void }) {
  const [sample, setSample] = useState(() => load<api.Sample>("sample"));
  const [wanted, setWanted] = useState<Choice>(() => load("choice") ?? { style: "funny", length: "medium" });
  const [photo, setPhoto] = useState<Photo>();
  const [policy, setPolicy] = useState<api.Policy>();
  const [accepted, setAccepted] = useState(false);
  const [sentId, setSentId] = useState<string>();
  const [empty, setEmpty] = useState(false);
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);

  // telefon może przeładować stronę po powrocie z aparatu
  useEffect(() => save("sample", sample), [sample]);
  useEffect(() => save("choice", wanted), [wanted]);

  const screen = home ? "start" : empty ? "empty" : sentId ? "done" : !sample ? "start" : photo ? "check" : "text";
  useAwake(screen === "text");

  // nowy ekran zaczyna się od góry, a czytnik ekranu odczytuje jego nagłówek
  const shown = useRef(screen);
  useEffect(() => {
    if (shown.current === screen) return;
    shown.current = screen;
    scrollTo(0, 0);
    const heading = document.querySelector<HTMLElement>("main:not([hidden]) h1");
    heading?.setAttribute("tabindex", "-1");
    heading?.focus({ preventScroll: true });
  }, [screen]);

  /** Wykonuje akcję, blokuje przyciski i zamienia błąd na komunikat. */
  async function run(action: () => Promise<void>) {
    setBusy(true);
    setMessage("");
    try {
      await action();
    } catch (error) {
      const status = error instanceof api.ApiError ? error.status : 0;
      if (status === 404 || status === 410) setPhoto(undefined);
      if (status === 409) await loadPolicy().catch(() => {});
      setMessage(MESSAGES[status >= 500 ? 503 : status] ?? "Nie udało się połączyć. Sprawdź internet i spróbuj ponownie.");
    } finally {
      setBusy(false);
    }
  }

  async function loadPolicy() {
    const next = await api.getPolicy();
    if (next.policy_version !== policy?.policy_version) setAccepted(false);
    setPolicy(next);
  }

  const newText = (id?: string, next = wanted) =>
    run(async () => {
      setWanted(next);
      try {
        setSample(await api.getText(id ?? (await api.getId()), next.length, next.style));
        setEmpty(false);
        setPhoto(undefined);
        setAccepted(false); // zgoda dotyczy jednej próbki
      } catch (error) {
        if (!(error instanceof api.ApiError && error.status === 503)) throw error;
        setEmpty(true);
      }
      setSentId(undefined);
      setHome(false);
    });

  function pick(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file) return;
    void run(async () => {
      const blob = await shrink(file).catch(() => {
        throw new api.ApiError(415);
      });
      if (photo) URL.revokeObjectURL(photo.url);
      setPhoto({ blob, url: URL.createObjectURL(blob) });
      await loadPolicy();
    });
  }

  const send = () =>
    run(async () => {
      await api.send(sample!, photo!.blob, policy!.policy_version);
      rememberSent(sample!.sample_id);
      URL.revokeObjectURL(photo!.url);
      setPhoto(undefined);
      setSample(undefined);
      setSentId(sample!.sample_id);
    });

  // na komputerze „aparat” otwiera tylko okno wyboru pliku
  const hasCamera = matchMedia("(pointer: coarse)").matches;

  const picker = (label: string, camera: boolean, primary = false) => (
    <label className={`button ${primary ? "" : "secondary"}`} aria-disabled={busy}>
      {label}
      <input type="file" accept="image/*" capture={camera ? "environment" : undefined} onChange={pick} disabled={busy} />
    </label>
  );

  const choice = <T extends string>(legend: string, options: [T, string][], value: T, choose: (next: T) => void) => (
    <fieldset disabled={busy}>
      <legend>{legend}</legend>
      {options.map(([id, label]) => (
        <label key={id}>
          <input type="radio" name={legend} checked={value === id} onChange={() => choose(id)} />
          {label}
        </label>
      ))}
    </fieldset>
  );

  /** Wybór stylu i długości; na ekranie z tekstem od razu losuje nowy. */
  const choices = (change: (next: Partial<Choice>) => void) => (
    <>
      {choice("Styl tekstu", STYLES, wanted.style, (style) => change({ style }))}
      {choice("Długość tekstu", LENGTHS, wanted.length, (length) => change({ length }))}
    </>
  );

  function content() {
    if (screen === "empty")
      return (
        <>
          <h1>Teksty się przygotowują</h1>
          <p>Bielik układa nowe. Zajrzyj za chwilę.</p>
          <button onClick={() => newText(sample?.sample_id)} disabled={busy}>
            Sprawdź teraz
          </button>
        </>
      );

    if (screen === "done")
      return (
        <>
          <h1>Dziękujemy!</h1>
          <p>Każda kolejna próbka uczy Bielika nowych kształtów liter.</p>
          <p>
            Numer próbki: <code>{sentId}</code>
          </p>
          <p>Podaj go, jeśli zechcesz poprosić o usunięcie próbki. Znajdziesz go też w zakładce „Postęp”.</p>
          <button onClick={() => newText()} disabled={busy}>
            Dodaj kolejną próbkę
          </button>
        </>
      );

    if (screen === "start" || !sample)
      return (
        <>
          <div className="hero">
            <div className="intro">
              <p className="badge">Zbieramy polskie pismo odręczne</p>
              <h1>Naucz Bielika czytać pismo</h1>
            </div>
            <div className="art">
              <Infographic />
            </div>
            <div className="controls">
              {choices((next) => setWanted({ ...wanted, ...next }))}
              <div className="actions row">
                <button onClick={() => newText()} disabled={busy}>
                  Zaczynam
                </button>
                {sample && (
                  <button className="secondary" onClick={() => setHome(false)} disabled={busy}>
                    Wróć do tekstu
                  </button>
                )}
              </div>
            </div>
          </div>
        </>
      );

    if (photo)
      return (
        <>
          <h1>Czy na zdjęciu jest cały tekst?</h1>
          <div className="compare">
            <img src={photo.url} alt="Twoje zdjęcie kartki" />
            <blockquote className="small">{sample.generated_text}</blockquote>
          </div>
          {policy && (
            <>
              <details>
                <summary>Zasady wykorzystania danych</summary>
                <p>{policy.text}</p>
              </details>
              <label className="check">
                <input type="checkbox" checked={accepted} onChange={(event) => setAccepted(event.target.checked)} />
                Mam ukończone 18 lat i akceptuję zasady
              </label>
            </>
          )}
          {policy ? (
            <>
              <button onClick={send} disabled={busy || !accepted} aria-describedby="hint">
                {busy ? "Wysyłam…" : "Wyślij"}
              </button>
              {!accepted && (
                <p id="hint" className="hint">
                  Żeby wysłać, zaznacz pole wyżej.
                </p>
              )}
            </>
          ) : (
            <button onClick={() => run(loadPolicy)} disabled={busy}>
              Wczytaj zasady
            </button>
          )}
          <div className="row">
            {hasCamera && picker("Zrób jeszcze raz", true)}
            {picker("Wybierz inne zdjęcie", false)}
          </div>
        </>
      );

    return (
      <>
        <h1>Przepisz odręcznie na kartce</h1>
        <p>Dokładnie, razem z interpunkcją. Potem zrób zdjęcie: cała kartka, jasne światło, bez cienia.</p>
        <blockquote>{sample.generated_text}</blockquote>
        {choices((next) => newText(sample.sample_id, { ...wanted, ...next }))}
        <button className="secondary" onClick={() => newText(sample.sample_id)} disabled={busy}>
          Losuj inny tekst
        </button>
        <div className="actions row">
          {hasCamera && picker("Zrób zdjęcie", true, true)}
          {picker("Wybierz zdjęcie", false, !hasCamera)}
        </div>
      </>
    );
  }

  return (
    <>
      {message && <p role="alert">{message}</p>}
      {content()}
    </>
  );
}

function Progress() {
  const [progress, setProgress] = useState<api.Progress | null>();
  const [sent] = useState(sentSamples);
  useEffect(() => {
    api.getProgress().then(setProgress, () => setProgress(null));
  }, []);
  if (progress === null)
    return (
      <main>
        <p role="alert">Nie udało się wczytać. Spróbuj za chwilę.</p>
      </main>
    );
  const count = (n?: number) => n?.toLocaleString("pl-PL") ?? "…";
  return (
    <main className="progress">
      <h1>Zebrane teksty</h1>
      <output>{count(progress?.samples)}</output>
      <p>
        w tym moje: <b>{count(progress?.mine)}</b>
      </p>
      {sent.length > 0 && (
        <details>
          <summary>Numery wysłanych próbek ({sent.length})</summary>
          <ul>
            {sent.map(({ id, at }) => (
              <li key={id}>
                <time dateTime={at}>{new Date(at).toLocaleString("pl-PL", { dateStyle: "short", timeStyle: "short" })}</time>
                <code>{id}</code>
              </li>
            ))}
          </ul>
          <p>Lista jest tylko w tej przeglądarce.</p>
        </details>
      )}
    </main>
  );
}

function About() {
  const [policy, setPolicy] = useState<string>();
  useEffect(() => {
    api.getPolicy().then(
      (next) => setPolicy(next.text),
      () => setPolicy("Nie udało się wczytać zasad. Spróbuj za chwilę."),
    );
  }, []);
  return (
    <main>
      <h1>O projekcie</h1>
      <p>
        Bielik to polski model językowy. Żeby nauczył się czytać pismo odręczne, potrzebuje zdjęć kartek od wielu osób
        i dokładnego tekstu, który na nich jest. Ty przepisujesz, a tekst już znamy.
      </p>
      <h2>Zasady wykorzystania danych</h2>
      <p>{policy ?? "Wczytuję…"}</p>
    </main>
  );
}
