"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

export default function HelpPage() {
  const [helpContent, setHelpContent] = useState("");

  useEffect(() => {
    fetch("http://localhost:8000/api/help")
      .then((r) => r.json())
      .then((d) => setHelpContent(d.content))
      .catch(() => setHelpContent("加载失败"));
  }, []);

  return (
    <div className="min-h-screen" style={{ backgroundColor: "var(--color-canvas)" }}>
      <div className="max-w-2xl mx-auto px-6 py-12">
        <Link
          href="/"
          className="inline-block mb-8 text-sm hover:underline"
          style={{ color: "var(--color-muted)" }}
        >
          ← 返回游戏
        </Link>

        <div className="card-surface">
          <ReactMarkdown
            remarkPlugins={[remarkGfm]}
            components={{
              h1: ({ children }) => (
                <h1
                  className="text-3xl mb-6"
                  style={{ fontFamily: "Cormorant Garamond, serif" }}
                >
                  {children}
                </h1>
              ),
              h2: ({ children }) => (
                <h2
                  className="text-xl mt-8 mb-4"
                  style={{ fontFamily: "Cormorant Garamond, serif", color: "var(--color-body-strong)" }}
                >
                  {children}
                </h2>
              ),
              h3: ({ children }) => (
                <h3
                  className="text-lg mt-6 mb-3"
                  style={{ fontFamily: "Inter, sans-serif", fontWeight: 500 }}
                >
                  {children}
                </h3>
              ),
              p: ({ children }) => (
                <p className="text-sm leading-relaxed mb-4" style={{ color: "var(--color-body)" }}>
                  {children}
                </p>
              ),
              table: ({ children }) => (
                <div className="overflow-x-auto mb-4">
                  <table
                    className="w-full text-sm"
                    style={{ borderCollapse: "collapse" }}
                  >
                    {children}
                  </table>
                </div>
              ),
              th: ({ children }) => (
                <th
                  className="text-left px-4 py-2 font-medium"
                  style={{
                    backgroundColor: "var(--color-surface-cream-strong)",
                    borderRadius: "var(--radius-sm)",
                  }}
                >
                  {children}
                </th>
              ),
              td: ({ children }) => (
                <td className="px-4 py-2" style={{ borderBottom: "1px solid var(--color-hairline)" }}>
                  {children}
                </td>
              ),
              ul: ({ children }) => (
                <ul className="list-disc list-inside mb-4 space-y-1" style={{ color: "var(--color-body)" }}>
                  {children}
                </ul>
              ),
              ol: ({ children }) => (
                <ol className="list-decimal list-inside mb-4 space-y-1" style={{ color: "var(--color-body)" }}>
                  {children}
                </ol>
              ),
              li: ({ children }) => (
                <li className="text-sm leading-relaxed">{children}</li>
              ),
              strong: ({ children }) => (
                <strong className="font-medium" style={{ color: "var(--color-body-strong)" }}>
                  {children}
                </strong>
              ),
              em: ({ children }) => (
                <em style={{ fontStyle: "italic" }}>{children}</em>
              ),
              hr: () => (
                <hr className="my-6" style={{ borderColor: "var(--color-hairline)" }} />
              ),
              code: ({ children }) => (
                <code
                  className="text-xs px-1 py-0.5 rounded"
                  style={{
                    backgroundColor: "var(--color-surface-cream-strong)",
                    fontFamily: "JetBrains Mono, monospace",
                  }}
                >
                  {children}
                </code>
              ),
            }}
          >
            {helpContent}
          </ReactMarkdown>
        </div>
      </div>
    </div>
  );
}