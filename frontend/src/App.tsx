import { useEffect, useMemo, useState, type ReactNode } from "react";
import DOMPurify from "dompurify";
import ReactMarkdown from "react-markdown";
import rehypeSanitize from "rehype-sanitize";
import remarkGfm from "remark-gfm";
import { FileText, Hammer, MessageSquarePlus, Send, Sparkles } from "lucide-react";

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "http://localhost:8000";

type Mode = "answer" | "ship30" | "artifact_markdown" | "artifact_html";
type Citation = { title: string; guest?: string; source_id: string; chunk_index: number; excerpt: string; score: number; url?: string };
type Artifact = { type: "markdown" | "html"; title: string; content: string };
type ChatMessage = { role: "user" | "assistant"; content: string; citations?: Citation[]; artifact?: Artifact | null };

const modes: { id: Mode; label: string; icon: ReactNode }[] = [
  { id: "answer", label: "Answer", icon: <Sparkles size={16} /> },
  { id: "ship30", label: "Essay", icon: <FileText size={16} /> },
  { id: "artifact_markdown", label: "Markdown", icon: <Hammer size={16} /> },
  { id: "artifact_html", label: "HTML", icon: <Hammer size={16} /> },
];

export default function App() {
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [input, setInput] = useState("What does Lenny's archive suggest about building durable growth loops?");
  const [mode, setMode] = useState<Mode>("answer");
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [artifact, setArtifact] = useState<Artifact | null>(null);
  const [health, setHealth] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    fetch(`${API_BASE}/health`).then((r) => r.json()).then(setHealth).catch(() => setHealth({ provider: "unknown", warnings: ["API unavailable"] }));
  }, []);

  const artifactHtml = useMemo(() => {
    if (!artifact) return "";
    if (artifact.type === "html") {
      return DOMPurify.sanitize(artifact.content, {
        FORBID_TAGS: ["script", "iframe", "object", "embed", "form", "input", "button"],
        FORBID_ATTR: ["onerror", "onload", "onclick", "onmouseover"],
      });
    }
    return "";
  }, [artifact]);

  async function send() {
    if (!input.trim() || loading) return;
    setLoading(true);
    setError(null);
    const userMessage = input.trim();
    setMessages((prev) => [...prev, { role: "user", content: userMessage }]);
    setInput("");
    try {
      const endpoint = sessionId ? `${API_BASE}/chat/${sessionId}` : `${API_BASE}/chat`;
      const resp = await fetch(endpoint, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: userMessage, user_id: "demo-user", mode }),
      });
      if (!resp.ok) throw new Error(`API returned ${resp.status}`);
      const data = await resp.json();
      setSessionId(data.session_id);
      setArtifact(data.artifact ?? artifact);
      setMessages((prev) => [...prev, { role: "assistant", content: data.answer, citations: data.citations, artifact: data.artifact }]);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Request failed");
    } finally {
      setLoading(false);
    }
  }

  function newChat() {
    setSessionId(null);
    setMessages([]);
    setArtifact(null);
    setError(null);
  }

  return (
    <main className="shell">
      <section className="chatPane">
        <header className="topbar">
          <div>
            <p className="eyebrow">Lenny transcript workspace</p>
            <h1>The Lenny Growth Assistant</h1>
          </div>
          <button className="iconButton" onClick={newChat} title="Start new chat"><MessageSquarePlus size={18} /></button>
        </header>

        <div className="status">
          <span>Provider: <strong>{health?.provider ?? "checking"}</strong></span>
          <span>Model: <strong>{health?.model ?? "unknown"}</strong></span>
          <span>Chunks: <strong>{health?.indexed_chunks ?? 0}</strong></span>
        </div>

        <div className="messages">
          {messages.length === 0 && (
            <div className="empty">
              <h2>Ask for grounded product advice, an essay, or a rendered artifact.</h2>
              <p>Answers cite transcript chunks and the viewer renders Markdown or isolated HTML beside the chat.</p>
            </div>
          )}
          {messages.map((m, index) => (
            <article className={`message ${m.role}`} key={index}>
              <ReactMarkdown remarkPlugins={[remarkGfm]} rehypePlugins={[rehypeSanitize]}>{m.content}</ReactMarkdown>
              {m.citations?.length ? (
                <div className="citations">
                  {m.citations.slice(0, 3).map((c) => (
                    <details key={`${c.source_id}-${c.chunk_index}`}>
                      <summary>{c.title} · chunk {c.chunk_index}</summary>
                      <p>{c.excerpt}</p>
                    </details>
                  ))}
                </div>
              ) : null}
            </article>
          ))}
          {error && <div className="error">{error}</div>}
        </div>

        <footer className="composer">
          <div className="modeRow">
            {modes.map((m) => (
              <button className={mode === m.id ? "mode active" : "mode"} onClick={() => setMode(m.id)} key={m.id}>{m.icon}{m.label}</button>
            ))}
          </div>
          <div className="inputRow">
            <textarea value={input} onChange={(e) => setInput(e.target.value)} onKeyDown={(e) => { if (e.key === "Enter" && (e.metaKey || e.ctrlKey)) send(); }} />
            <button className="send" onClick={send} disabled={loading} title="Send"><Send size={18} /></button>
          </div>
        </footer>
      </section>

      <aside className="artifactPane">
        <div className="artifactHeader">
          <p className="eyebrow">Artifact viewer</p>
          <h2>{artifact?.title ?? "No artifact yet"}</h2>
        </div>
        <div className="artifactBody">
          {!artifact && <p className="muted">Choose Markdown or HTML mode and ask for a brief, playbook, landing-page snippet, or memo.</p>}
          {artifact?.type === "markdown" && <ReactMarkdown remarkPlugins={[remarkGfm]} rehypePlugins={[rehypeSanitize]}>{artifact.content}</ReactMarkdown>}
          {artifact?.type === "html" && <iframe title="Generated HTML artifact" sandbox="" srcDoc={artifactHtml} />}
        </div>
      </aside>
    </main>
  );
}
