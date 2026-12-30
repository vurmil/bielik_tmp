export type Length = "short" | "medium" | "long";
export type Style = "normal" | "funny" | "serious";
export type Sample = { sample_id: string; generated_text: string; word_count: number; policy_version: string };
export type Progress = { samples: number; mine: number };
export type Policy = { policy_version: string; text: string };

export class ApiError extends Error {
  constructor(readonly status: number) {
    super(`HTTP ${status}`);
  }
}

async function call<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`/v1${path}`, init);
  if (!response.ok) throw new ApiError(response.status);
  return response.json();
}

export const getPolicy = () => call<Policy>("/policy");
export const getProgress = () => call<Progress>("/progress");
export const getId = () => call<{ sample_id: string }>("/sample/id").then((r) => r.sample_id);
export const getText = (id: string, length: Length, style: Style) =>
  call<Sample>(`/sample/text?sample_id=${id}&length=${length}&style=${style}`);

export async function send({ sample_id: id, generated_text }: Sample, photo: Blob, policyVersion: string) {
  const form = new FormData();
  form.append("sample_id", id);
  form.append("generated_text", generated_text); // inna karta mogła zmienić tekst tej próbki
  form.append("photo", photo, "photo.jpg");
  await call("/sample/pair", { method: "POST", body: form });
  await call("/sample/send", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ sample_id: id, policy_version: policyVersion, policy_accepted: true, adult: true }),
  });
}
