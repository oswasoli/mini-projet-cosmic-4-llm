import React, { useState } from "react";
import api from "./api";

const DeleteConversation = ({ conversationId, conversationTitle, onDeleted }) => {
  const [confirming, setConfirming] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const handleConfirmDelete = async () => {
    setMessage("");
    setError("");

    if (!conversationId) {
      setError("Conversation not found");
      return;
    }

    setLoading(true);

    try {
      const response = await api.delete(`/conversations/${conversationId}`);
      const serverMessage = response.data?.message || "Conversation deleted successfully";

      setConfirming(false);
      setMessage(serverMessage);

      if (typeof onDeleted === "function") {
        onDeleted(conversationId);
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
    <div style={{ maxWidth: "460px", margin: "2rem auto", fontFamily: "sans-serif" }}>
      {!confirming ? (
        <button
          type="button"
          onClick={() => {
            setMessage("");
            setError("");
            setConfirming(true);
          }}
          disabled={loading}
          style={{
            padding: "0.5rem 1rem",
            backgroundColor: "#c5221f",
            color: "#ffffff",
            border: "none",
            borderRadius: "4px",
            cursor: "pointer",
          }}
        >
          Delete Conversation
        </button>
      ) : (
        <div
          style={{
            padding: "0.75rem",
            border: "1px solid #f5c2c7",
            backgroundColor: "#fff5f5",
            borderRadius: "4px",
          }}
        >
          <p style={{ margin: "0 0 0.75rem 0" }}>
            Delete conversation{conversationTitle ? ` "${conversationTitle}"` : ""}?
          </p>
          <div style={{ display: "flex", gap: "0.5rem" }}>
            <button
              type="button"
              onClick={handleConfirmDelete}
              disabled={loading}
              style={{
                padding: "0.45rem 0.9rem",
                backgroundColor: "#c5221f",
                color: "#ffffff",
                border: "none",
                borderRadius: "4px",
                cursor: "pointer",
              }}
            >
              {loading ? "Deleting..." : "Confirm Delete"}
            </button>
            <button
              type="button"
              onClick={() => setConfirming(false)}
              disabled={loading}
              style={{
                padding: "0.45rem 0.9rem",
                backgroundColor: "#e0e0e0",
                color: "#222",
                border: "none",
                borderRadius: "4px",
                cursor: "pointer",
              }}
            >
              Cancel
            </button>
          </div>
        </div>
      )}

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
    </div>
  );
};

export default DeleteConversation;
