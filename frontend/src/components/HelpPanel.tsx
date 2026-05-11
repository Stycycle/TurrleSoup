"use client";

import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

interface HelpPanelProps {
  isOpen: boolean;
  onClose: () => void;
  content?: string;
}

export default function HelpPanel({ isOpen, onClose, content }: HelpPanelProps) {
  if (!isOpen) return null;

  return (
    <div
      className="fixed inset-0 flex items-center justify-center z-50"
      style={{ backgroundColor: "rgba(20, 20, 19, 0.6)" }}
      onClick={onClose}
    >
      <div
        className="card-surface max-w-2xl w-full mx-4 max-h-[80vh] overflow-y-auto"
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex justify-end mb-4">
          <button
            onClick={onClose}
            className="text-[var(--color-muted)] hover:text-[var(--color-ink)] text-2xl leading-none w-8 h-8 flex items-center justify-center rounded-full hover:bg-[var(--color-surface-soft)] transition-colors"
          >
            ×
          </button>
        </div>
        {content ? (
          <ReactMarkdown
            remarkPlugins={[remarkGfm]}
            components={{
              h1: ({ children }) => (
                <h1 className="text-2xl mb-4" style={{ fontFamily: "Cormorant Garamond, serif" }}>
                  {children}
                </h1>
              ),
              h2: ({ children }) => (
                <h2 className="text-lg mt-6 mb-3" style={{ fontFamily: "Inter, sans-serif", fontWeight: 500 }}>
                  {children}
                </h2>
              ),
              h3: ({ children }) => (
                <h3 className="text-base mt-4 mb-2" style={{ fontFamily: "Inter, sans-serif", fontWeight: 500 }}>
                  {children}
                </h3>
              ),
              p: ({ children }) => (
                <p className="text-sm leading-relaxed mb-3" style={{ color: "var(--color-body)" }}>
                  {children}
                </p>
              ),
              table: ({ children }) => (
                <div className="overflow-x-auto mb-4">
                  <table className="w-full text-sm">{children}</table>
                </div>
              ),
              th: ({ children }) => (
                <th
                  className="text-left px-3 py-2 font-medium text-xs"
                  style={{
                    backgroundColor: "var(--color-surface-cream-strong)",
                    borderRadius: "var(--radius-sm)",
                  }}
                >
                  {children}
                </th>
              ),
              td: ({ children }) => (
                <td className="px-3 py-2 text-sm" style={{ borderBottom: "1px solid var(--color-hairline)" }}>
                  {children}
                </td>
              ),
              ul: ({ children }) => (
                <ul className="list-disc list-inside mb-3 space-y-1" style={{ color: "var(--color-body)" }}>
                  {children}
                </ul>
              ),
              ol: ({ children }) => (
                <ol className="list-decimal list-inside mb-3 space-y-1" style={{ color: "var(--color-body)" }}>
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
              hr: () => (
                <hr className="my-4" style={{ borderColor: "var(--color-hairline)" }} />
              ),
            }}
          >
            {content}
          </ReactMarkdown>
        ) : (
          <p className="text-sm" style={{ color: "var(--color-muted)" }}>加载中...</p>
        )}
      </div>
    </div>
  );
}