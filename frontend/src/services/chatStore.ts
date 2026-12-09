// AI Agronom chat sessions. Stored per browser in localStorage (a convenience: losing it loses only
// chat history). Messages go through the backend (/api/chat) — the Gemini key never reaches the browser.
import { useEffect, useState } from 'react';
import { api, ApiError } from '../lib/api';

export interface Message {
  id: string;
  text: string;
  sender: 'user' | 'ai';
  timestamp: Date;
  intro?: boolean; // greeting, rendered in the current UI language
  error?: string; // backend error code, rendered as localized text
}

export interface ChatSession {
  id: string;
  title: string;
  messages: Message[];
  updatedAt: Date;
}

type Listener = () => void;
const KEY = 'korgon_ai_chats';
const uid = () => (crypto.randomUUID ? crypto.randomUUID() : Math.random().toString(36).slice(2, 10));
const intro = (): Message => ({ id: 'intro', text: '', sender: 'ai', timestamp: new Date(), intro: true });

class ChatStore {
  private sessions: ChatSession[] = [];
  private activeSessionId = '';
  private isLoading = false;
  private listeners = new Set<Listener>();

  constructor() {
    try {
      const parsed = JSON.parse(localStorage.getItem(KEY) || '[]');
      if (Array.isArray(parsed) && parsed.length) {
        this.sessions = parsed.map((s: any) => ({
          ...s,
          updatedAt: new Date(s.updatedAt || Date.now()),
          messages: (s.messages || []).map((m: any) => ({ ...m, timestamp: new Date(m.timestamp) })),
        }));
        this.activeSessionId = this.sessions[0].id;
        return;
      }
    } catch {
      /* corrupted or unavailable storage: start fresh */
    }
    const first: ChatSession = { id: uid(), title: '', messages: [intro()], updatedAt: new Date() };
    this.sessions = [first];
    this.activeSessionId = first.id;
  }

  private save() {
    try {
      localStorage.setItem(KEY, JSON.stringify(this.sessions));
    } catch {
      /* ignore */
    }
  }

  private notify() {
    this.save();
    this.listeners.forEach((l) => l());
  }

  subscribe(l: Listener) {
    this.listeners.add(l);
    return () => {
      this.listeners.delete(l);
    };
  }

  getSessions = () => this.sessions;
  getActiveSessionId = () => this.activeSessionId;
  getIsLoading = () => this.isLoading;

  setActiveSessionId(id: string) {
    this.activeSessionId = id;
    this.notify();
  }

  createNewChat() {
    const s: ChatSession = { id: uid(), title: '', messages: [intro()], updatedAt: new Date() };
    this.sessions = [s, ...this.sessions];
    this.activeSessionId = s.id;
    this.notify();
  }

  deleteSession(id: string) {
    this.sessions = this.sessions.filter((s) => s.id !== id);
    if (!this.sessions.length) return this.createNewChat();
    if (this.activeSessionId === id) this.activeSessionId = this.sessions[0].id;
    this.notify();
  }

  updateSessionTitle(id: string, title: string) {
    this.sessions = this.sessions.map((s) => (s.id === id ? { ...s, title, updatedAt: new Date() } : s));
    this.notify();
  }

  private patch(id: string, fn: (s: ChatSession) => ChatSession) {
    this.sessions = this.sessions.map((s) => (s.id === id ? fn(s) : s));
  }

  async sendMessage(text: string) {
    const sid = this.activeSessionId;
    const session = this.sessions.find((s) => s.id === sid);
    if (!text.trim() || !session || this.isLoading) return;
    const userMsg: Message = { id: uid(), text, sender: 'user', timestamp: new Date() };
    const words = text.split(/\s+/);
    this.patch(sid, (s) => ({
      ...s,
      title: s.title || words.slice(0, 4).join(' ') + (words.length > 4 ? '…' : ''),
      messages: [...s.messages, userMsg],
      updatedAt: new Date(),
    }));
    this.isLoading = true;
    this.notify();

    const history = session.messages
      .filter((m) => !m.intro && !m.error)
      .slice(-40)
      .map((m) => ({ role: m.sender === 'user' ? 'user' : 'model', text: m.text }));
    let reply: Message;
    try {
      const data = await api<{ text: string }>('/api/chat', { json: { message: text, history } });
      reply = { id: uid(), text: data.text, sender: 'ai', timestamp: new Date() };
    } catch (e) {
      reply = { id: uid(), text: '', sender: 'ai', timestamp: new Date(), error: e instanceof ApiError ? e.code : 'generic' };
    }
    this.patch(sid, (s) => ({ ...s, messages: [...s.messages, reply], updatedAt: new Date() }));
    this.isLoading = false;
    this.notify();
  }
}

export const chatStore = new ChatStore();

export function useChatStore() {
  const read = () => ({
    sessions: chatStore.getSessions(),
    activeSessionId: chatStore.getActiveSessionId(),
    isLoading: chatStore.getIsLoading(),
  });
  const [state, setState] = useState(read);
  useEffect(() => chatStore.subscribe(() => setState(read())), []);
  return state;
}
