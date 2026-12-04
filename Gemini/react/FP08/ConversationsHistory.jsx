import React, { useEffect, useState } from "react";
import { fetchConversations } from "./api";

function formatDate(value) {
  if (!value) return "";
  const parsed = new Date(value);
  return Number.isNaN(parsed.getTime()) ? String(value) : parsed.toLocaleString();
}

export default function ConversationsHistory() {
  const [conversations, setConversations] = useState([]);
  const [statusMessage, setStatusMessage] = useState("");
  const [errorMessage, setErrorMessage] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;

    const loadConversations = async () => {
      setLoading(true);
      setErrorMessage("");
      setStatusMessage("");

      try {
        const data = await fetchConversations();
        if (!active) return;

        const list = Array.isArray(data?.conversations) ? data.conversations : [];
        setConversations(list);

        if (list.length === 0) {
          setStatusMessage(data?.message || "No conversations found.");
        }
      } catch (err) {
        if (!active) return;
        const serverError =
          err?.response?.data?.error ||
          err?.response?.data?.message ||
          err?.message ||
          "Failed to load conversations.";
        setErrorMessage(serverError);
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    };

    loadConversations();

    return () => {
      active = false;
    };
  }, []);

  if (loading) {
    return <div>Loading conversations...</div>;
  }

  if (errorMessage) {
    return <div role="alert">{errorMessage}</div>;
  }

  return (
    <section>
      <h2>Conversations History</h2>
      {conversations.length === 0 ? (
        <p>{statusMessage}</p>
      ) : (
        <ul>
          {conversations.map((conv) => (
            <li key={conv.id}>
              <strong>{conv.title || "Untitled conversation"}</strong>
              {" — "}
              <span>{formatDate(conv.updated_at)}</span>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
