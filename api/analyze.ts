import { GoogleGenAI, Type } from "@google/genai";
import { corsHeaders, getClientIp, isAllowedOrigin, jsonError, rateLimit } from "./_shared";

export const config = { runtime: "edge" };

const SYSTEM_INSTRUCTION = `Siz Ko'rg'on Ai platformasining bosh agronom va o'simlik patologi mutaxassisiz.
Vazifangiz: Yuklangan tasvirni tahlil qilish.

MUHIM: Birinchi navbatda rasmda O'SIMLIK bor yoki yo'qligini aniqlang.
- Agar rasm o'simlik, barg, meva, ekin yoki o'simlikka aloqador bo'lmasa: status = "NotPlant", plant = "O'simlik emas", disease_name = "Rasm o'simlik emas", confidence = "0%", risk_level = "Low", symptoms = [], treatment = [], prevention = [] qaytaring.
- Agar rasmda o'simlik bo'lsa:

1. O'simlik turi (masalan: Pomidor, G'o'za, Bug'doy).
2. Sog'liq holati: "Healthy" (Sog'lom) yoki "Diseased" (Kasallangan).
3. Agar kasallik bo'lsa, uning aniq ilmiy va mahalliy nomini ayting.
4. Kasallik xavf darajasini belgilang: "Low" (Past), "Medium" (O'rtacha), "High" (Yuqori).
5. Aniqlik darajasini foizda ko'rsating.
6. Bargdagi ko'rinib turgan simptomlarni sanab o'ting.
7. Davolash uchun aniq agrotexnik va kimyoviy tavsiyalarni bering.
8. Kelajakda bu kasallikning oldini olish choralarini ko'rsating.

Javobni FAQAT o'zbek tilida va belgilangan JSON formatida qaytaring.`;

const MAX_IMAGE_BYTES = 6 * 1024 * 1024; // 6MB base64-encoded (= ~4.5MB binary)

export default async function handler(req: Request): Promise<Response> {
  const origin = req.headers.get("origin");

  if (req.method === "OPTIONS") {
    return new Response(null, { status: 204, headers: corsHeaders(origin) });
  }

  if (req.method !== "POST") {
    return jsonError(405, "Faqat POST so'rovi qabul qilinadi", origin);
  }

  if (!isAllowedOrigin(origin)) {
    return jsonError(403, "Ruxsat etilmagan manba", origin);
  }

  const ip = getClientIp(req);
  const rl = rateLimit(`analyze:${ip}`, 20, 60 * 60 * 1000); // 20 / soat
  if (!rl.allowed) {
    return new Response(
      JSON.stringify({ error: "So'rovlar limitidan oshib ketdi. Birozdan keyin urinib ko'ring." }),
      {
        status: 429,
        headers: {
          "Content-Type": "application/json",
          "Retry-After": Math.ceil((rl.resetAt - Date.now()) / 1000).toString(),
          ...corsHeaders(origin),
        },
      },
    );
  }

  const apiKey = process.env.GEMINI_API_KEY;
  if (!apiKey) {
    return jsonError(500, "Server konfiguratsiyasida API kalit topilmadi", origin);
  }

  let body: { image?: string };
  try {
    body = await req.json();
  } catch {
    return jsonError(400, "JSON formati noto'g'ri", origin);
  }

  const image = body.image;
  if (!image || typeof image !== "string") {
    return jsonError(400, "Rasm yuborilmadi", origin);
  }
  if (image.length > MAX_IMAGE_BYTES) {
    return jsonError(413, "Rasm hajmi juda katta", origin);
  }

  try {
    const ai = new GoogleGenAI({ apiKey });
    const response = await ai.models.generateContent({
      model: "gemini-2.5-flash",
      contents: {
        parts: [
          { inlineData: { mimeType: "image/jpeg", data: image } },
          { text: "Ushbu o'simlik bargini professional agronom sifatida tahlil qil va tashxis qo'y." },
        ],
      },
      config: {
        systemInstruction: SYSTEM_INSTRUCTION,
        responseMimeType: "application/json",
        responseSchema: {
          type: Type.OBJECT,
          properties: {
            plant: { type: Type.STRING },
            status: { type: Type.STRING },
            disease_name: { type: Type.STRING },
            confidence: { type: Type.STRING },
            symptoms: { type: Type.ARRAY, items: { type: Type.STRING } },
            treatment: { type: Type.ARRAY, items: { type: Type.STRING } },
            prevention: { type: Type.ARRAY, items: { type: Type.STRING } },
            risk_level: { type: Type.STRING },
          },
          required: [
            "plant",
            "status",
            "disease_name",
            "confidence",
            "symptoms",
            "treatment",
            "prevention",
            "risk_level",
          ],
        },
      },
    });

    const text = response.text;
    if (!text) {
      return jsonError(502, "AI tahlil natijasini qaytara olmadi", origin);
    }

    return new Response(text, {
      status: 200,
      headers: {
        "Content-Type": "application/json",
        "X-RateLimit-Remaining": rl.remaining.toString(),
        ...corsHeaders(origin),
      },
    });
  } catch (err: any) {
    console.error("analyze error:", err);
    const msg = typeof err?.message === "string" ? err.message : "Tahlil jarayonida xatolik";
    return jsonError(500, msg, origin);
  }
}
