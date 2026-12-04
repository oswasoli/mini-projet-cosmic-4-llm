import React, { useState } from "react";
import api from "./api";

const extractReplyText = (replyObj) => {
  const parts = replyObj?.content?.parts;
  if (!Array.isArray(parts)) {
    return "";
  }
  return parts
    .map((part) => (typeof part === "string" ? part : JSON.stringify(part)))
    .join("");
};

const RegenerateResponse = ({ conversationId, messageId, onRegenerated }) => {
  const [reply, setReply] = useState(null);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const handleRegenerate = async () => {
    setMessage("");
    setError("");
    setReply(null);

    if (!conversationId || !messageId) {
      setError("Conversation or message not found");
      return;
    }

    setLoading(true);

    try {
      const response = await api.post(
        `/conversations/${conversationId}/messages/${messageId}/regenerate`
      );

      const newReply = response.data?.reply || null;
      const serverMessage =
        response.data?.message || "Response regenerated successfully";

      setReply(newReply);
      setMessage(serverMessage);

      if (typeof onRegenerated === "function") {
        onRegenerated(response.data);
      }
    } catch (err) {
      const serverError =
        err.response?.data?.error ||
        err.message ||
        "Unable to connect to the server";
      setError(serverError);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={{ maxWidth: "600px", margin: "1rem auto", fontFamily: "sans-serif" }}>
      <button
        type="button"
        onClick={handleRegenerate}
        disabled={loading}
        style={{
          padding: "0.5rem 1rem",
          cursor: "pointer",
          borderRadius: "4px",
          border: "1px solid #333",
          backgroundColor: "#ffffff",
          color: "#222",
        }}
      >
        {loading ? "Regenerating..." : "Regenerate"}
      </button>

      {message && (
        <div
          role="status"
          style={{
            marginTop: "0.75rem",
            padding: "0.75rem",
            backgroundColor: "#e6f4ea",
            color: "#1e7e34",
            borderRadius: "4px",
          }}
        >
          {message}
        </div>
      )}

      {error && (
        <div
          role="alert"
          style={{
            marginTop: "0.75rem",
            padding: "0.75rem",
            backgroundColor: "#fce8e6",
            color: "#c5221f",
            borderRadius: "4px",
          }}
        >
          {error}
        </div>
      )}

      {reply && (
        <div
          style={{
            marginTop: "0.75rem",
            padding: "1rem",
            border: "1px solid #ddd",
            borderRadius: "6px",
            backgroundColor: "#fafafa",
          }}
        >
          <div style={{ fontWeight: "bold", marginBottom: "0.35rem" }}>
            {reply.author?.role || "assistant"}
          </div>
          <div>{extractReplyText(reply)}</div>
        </div>
      )}
    </div>
  );
};

export default RegenerateResponse;
