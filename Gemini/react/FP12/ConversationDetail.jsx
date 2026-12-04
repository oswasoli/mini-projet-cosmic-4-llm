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

const ConversationDetail = ({ id }) => {
  const [conversation, setConversation] = useState(null);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let isMounted = true;

    const fetchConversation = async () => {
      setLoading(true);
      setMessage("");
      setError("");

      if (!id) {
        if (isMounted) {
          setError("Conversation ID is required");
          setConversation(null);
          setLoading(false);
        }
        return;
      }

      try {
        const response = await api.get(`/conversations/${id}`);
        if (!isMounted) {
          return;
        }
        setConversation(response.data?.conversation || null);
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
      } finally {
        if (isMounted) {
          setLoading(false);
        }
      }
    };

    fetchConversation();

    return () => {
      isMounted = false;
    };
  }, [id]);

  const messages = extractMessagesFromMapping(conversation?.mapping);

  return (
    <div style={{ maxWidth: "640px", margin: "2rem auto", fontFamily: "sans-serif" }}>
      {loading && <p>Loading conversation...</p>}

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
          <h2>{conversation.title || "Untitled conversation"}</h2>

          {message && (
            <div
              role="status"
              style={{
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
            <p>No messages in this conversation.</p>
          ) : (
            <ul style={{ listStyle: "none", padding: 0, margin: 0 }}>
              {messages.map((msg, idx) => (
                <li
                  key={msg.id || idx}
                  style={{
                    padding: "0.75rem 1rem",
                    marginBottom: "0.5rem",
                    border: "1px solid #ddd",
                    borderRadius: "6px",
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

export default ConversationDetail;
