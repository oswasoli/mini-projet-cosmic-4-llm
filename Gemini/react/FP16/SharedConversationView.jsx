import React, { useEffect, useState } from "react";
import api from "./api";

const extractMessageText = (msg) => {
  const parts = msg?.content?.parts;
  if (!Array.isArray(parts)) {
    return "";
  }
  return parts
    .map((part) => (typeof part === "string" ? part : JSON.stringify(part)))
    .join("");
};

const extractMessagesFromMapping = (mapping) => {
  if (!mapping || typeof mapping !== "object") {
    return [];
  }
  return Object.values(mapping)
    .map((node) => node?.message)
    .filter((msg) => Boolean(msg && typeof msg === "object"))
    .sort((a, b) => {
      const tA = a.created_at ? new Date(a.created_at).getTime() : 0;
      const tB = b.created_at ? new Date(b.created_at).getTime() : 0;
      return tA - tB;
    });
};

const SharedConversationView = ({ acronym }) => {
  const [conversation, setConversation] = useState(null);
  const [sharedInfo, setSharedInfo] = useState(null);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let isMounted = true;

    const loadSharedConversation = async () => {
      setLoading(true);
      setMessage("");
      setError("");

      if (!acronym) {
        if (isMounted) {
          setError("Shared link not found");
          setConversation(null);
          setSharedInfo(null);
          setLoading(false);
        }
        return;
      }

      try {
        const response = await api.get(`/shared/${acronym}`);
        if (!isMounted) {
          return;
        }
        setConversation(response.data?.conversation || null);
        setSharedInfo(response.data?.shared_conversation || null);
        setMessage(response.data?.message || "");
      } catch (err) {
        if (!isMounted) {
          return;
        }
        const serverError =
          err.response?.data?.error ||
          err.message ||
          "Unable to connect to the server";
        setError(serverError);
        setConversation(null);
        setSharedInfo(null);
      } finally {
        if (isMounted) {
          setLoading(false);
        }
      }
    };

    loadSharedConversation();

    return () => {
      isMounted = false;
    };
  }, [acronym]);

  const messages = extractMessagesFromMapping(conversation?.mapping);

  return (
    <div
      aria-readonly="true"
      style={{ maxWidth: "660px", margin: "2rem auto", fontFamily: "sans-serif" }}
    >
      {loading && <p>Loading shared conversation...</p>}

      {error && !loading && (
        <div
          role="alert"
          style={{
            marginBottom: "1rem",
            padding: "0.75rem",
            backgroundColor: "#fce8e6",
            color: "#c5221f",
            borderRadius: "4px",
          }}
        >
          {error}
        </div>
      )}

      {conversation && !loading && (
        <div>
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "baseline" }}>
            <h2 style={{ margin: 0 }}>{conversation.title || "Untitled conversation"}</h2>
            <span style={{ fontSize: "0.8rem", color: "#666" }}>Read-only</span>
          </div>

          {sharedInfo?.link && (
            <div style={{ marginTop: "0.4rem", fontSize: "0.85rem", color: "#555" }}>
              Shared link: {sharedInfo.link}
            </div>
          )}

          {message && (
            <div
              role="status"
              style={{
                marginTop: "0.75rem",
                marginBottom: "1rem",
                padding: "0.5rem 0.75rem",
                backgroundColor: "#e6f4ea",
                color: "#1e7e34",
                borderRadius: "4px",
              }}
            >
              {message}
            </div>
          )}

          {messages.length === 0 ? (
            <p style={{ marginTop: "1rem" }}>No messages in this conversation.</p>
          ) : (
            <ul style={{ listStyle: "none", padding: 0, margin: "1rem 0 0 0" }}>
              {messages.map((msg, idx) => (
                <li
                  key={msg.id || idx}
                  style={{
                    padding: "0.75rem 1rem",
                    marginBottom: "0.5rem",
                    border: "1px solid #ddd",
                    borderRadius: "6px",
                    backgroundColor: "#fafafa",
                  }}
                >
                  <div style={{ fontWeight: "bold", marginBottom: "0.25rem" }}>
                    {msg.author?.role || "unknown"}
                  </div>
                  <div>{extractMessageText(msg)}</div>
                </li>
              ))}
            </ul>
          )}
        </div>
      )}
    </div>
  );
};

export default SharedConversationView;
