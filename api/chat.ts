import { GoogleGenAI } from "@google/genai";
import { corsHeaders, getClientIp, isAllowedOrigin, jsonError, rateLimit } from "./_shared";

export const config = { runtime: "edge" };

const SYSTEM_INSTRUCTION =
  "Siz Ko'rg'on Ai platformasining tajribali agronomi va o'simlikshunos olimisiz. Fermerlarga qisqa, aniq va foydali maslahatlar bering. Javoblaringiz o'zbek tilida bo'lsin.";

interface HistoryPart {
  role: "user" | "model";
  parts: { text: string }[];
}

const MAX_MESSAGE_LEN = 4000;
const MAX_HISTORY_ITEMS = 40;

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
  const rl = rateLimit(`chat:${ip}`, 60, 60 * 60 * 1000); // 60 xabar / soat
  if (!rl.allowed) {
    return new Response(
      JSON.stringify({ error: "Xabarlar limitidan oshib ketdi. Birozdan keyin urinib ko'ring." }),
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

  let body: { message?: string; history?: HistoryPart[] };
  try {
    body = await req.json();
  } catch {
    return jsonError(400, "JSON formati noto'g'ri", origin);
  }

  const message = (body.message ?? "").trim();
  if (!message) {
    return jsonError(400, "Xabar bo'sh", origin);
  }
  if (message.length > MAX_MESSAGE_LEN) {
    return jsonError(413, "Xabar juda uzun", origin);
  }

  const rawHistory = Array.isArray(body.history) ? body.history : [];
  const history: HistoryPart[] = rawHistory
    .slice(-MAX_HISTORY_ITEMS)
    .filter(
      (h) =>
        h &&
        (h.role === "user" || h.role === "model") &&
        Array.isArray(h.parts) &&
        h.parts.every((p) => typeof p?.text === "string"),
    );

  try {
    const ai = new GoogleGenAI({ apiKey });
    const chat = ai.chats.create({
      model: "gemini-2.5-flash",
      config: { systemInstruction: SYSTEM_INSTRUCTION },
      history: history.length
        ? history
        : [
            { role: "user", parts: [{ text: "Salom" }] },
            {
              role: "model",
              parts: [
                {
                  text: "Assalomu alaykum! Men Ko'rg'on Ai agronomi sifatida fermerlarga professional yordam berishga tayyorman.",
                },
              ],
            },
          ],
    });

    const result = await chat.sendMessage({ message });
    const text = result.text ?? "";

    return new Response(JSON.stringify({ text }), {
      status: 200,
      headers: {
        "Content-Type": "application/json",
        "X-RateLimit-Remaining": rl.remaining.toString(),
        ...corsHeaders(origin),
      },
    });
  } catch (err: any) {
    console.error("chat error:", err);
    const msg = typeof err?.message === "string" ? err.message : "Chat jarayonida xatolik";
    return jsonError(500, msg, origin);
  }
}
