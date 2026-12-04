import React, { useState } from "react";
import api from "./api";

const ShareConversation = ({ conversationId, onShared }) => {
  const [shareLink, setShareLink] = useState("");
  const [sharedConversation, setSharedConversation] = useState(null);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const handleShare = async () => {
    setMessage("");
    setError("");
    setShareLink("");
    setSharedConversation(null);

    if (!conversationId) {
      setError("Conversation ID is required");
      return;
    }

    setLoading(true);

    try {
      const response = await api.post(`/conversations/${conversationId}/share`);
      const sharedData = response.data?.shared_conversation || null;
      const linkValue = response.data?.link || sharedData?.link || "";
      const serverMessage = response.data?.message || "Conversation shared successfully";

      setSharedConversation(sharedData);
      setShareLink(linkValue);
      setMessage(serverMessage);

      if (typeof onShared === "function") {
        onShared(sharedData);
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
    <div style={{ maxWidth: "520px", margin: "2rem auto", fontFamily: "sans-serif" }}>
      <button
        type="button"
        onClick={handleShare}
        disabled={loading}
        style={{
          padding: "0.55rem 1.1rem",
          cursor: "pointer",
          borderRadius: "4px",
          border: "1px solid #1a73e8",
          backgroundColor: "#1a73e8",
          color: "#ffffff",
        }}
      >
        {loading ? "Sharing..." : "Share"}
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

      {shareLink && (
        <div
          style={{
            marginTop: "0.75rem",
            padding: "0.75rem",
            border: "1px solid #ddd",
            borderRadius: "4px",
            backgroundColor: "#fafafa",
            wordBreak: "break-all",
          }}
        >
          <div>
            <strong>Share Link:</strong>{" "}
            <a href={shareLink} target="_blank" rel="noopener noreferrer">
              {shareLink}
            </a>
          </div>
          {sharedConversation?.acronym && (
            <div style={{ marginTop: "0.25rem", fontSize: "0.85rem", color: "#555" }}>
              <strong>Code:</strong> {sharedConversation.acronym}
            </div>
          )}
        </div>
      )}
    </div>
  );
};

export default ShareConversation;
