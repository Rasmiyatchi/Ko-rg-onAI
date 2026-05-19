import { AnalysisResult } from "../types";

export const analyzePlantImage = async (base64Image: string): Promise<AnalysisResult> => {
  let response: Response;
  try {
    response = await fetch("/api/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ image: base64Image }),
    });
  } catch (err: any) {
    throw new Error(
      "Tarmoqqa ulanish xatosi. Iltimos, internetingiz barqarorligini tekshiring.",
    );
  }

  if (!response.ok) {
    let message = `Server xatosi (${response.status})`;
    try {
      const data = await response.json();
      if (data?.error) message = data.error;
    } catch {
      // body not JSON — keep default
    }
    if (response.status === 429) {
      throw new Error(message || "So'rovlar limitidan oshib ketdi.");
    }
    if (response.status === 413) {
      throw new Error("Rasm hajmi juda katta. Iltimos, kichikroq rasm yuklang.");
    }
    throw new Error(message);
  }

  try {
    return (await response.json()) as AnalysisResult;
  } catch {
    throw new Error("AI tahlil natijasini o'qib bo'lmadi.");
  }
};
