import React, { useEffect, useState } from "react";
import api from "./api";

const RenameConversation = ({ conversation, onRenamed }) => {
  const [title, setTitle] = useState(conversation?.title || "");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    setTitle(conversation?.title || "");
  }, [conversation]);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setMessage("");
    setError("");

    const conversationId = conversation?.id;
    if (!conversationId) {
      setError("Conversation not found");
      return;
    }

    setLoading(true);

    try {
      const response = await api.patch(`/conversations/${conversationId}`, { title });
      const updatedConv = response.data?.conversation || null;
      const serverMessage = response.data?.message || "Conversation renamed successfully";

      setMessage(serverMessage);
      if (updatedConv?.title !== undefined) {
        setTitle(updatedConv.title);
      }

      if (typeof onRenamed === "function") {
        onRenamed(updatedConv);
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
      <h2>Rename Conversation</h2>

      <form onSubmit={handleSubmit} noValidate>
        <div style={{ marginBottom: "0.75rem" }}>
          <label htmlFor="renameTitle" style={{ display: "block", marginBottom: "0.25rem" }}>
            Title
          </label>
          <input
            id="renameTitle"
            type="text"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="Enter new conversation title"
            style={{ width: "100%", padding: "0.5rem", boxSizing: "border-box" }}
          />
        </div>

        <button
          type="submit"
          disabled={loading}
          style={{ width: "100%", padding: "0.6rem", cursor: "pointer" }}
        >
          {loading ? "Saving..." : "Rename Conversation"}
        </button>
      </form>

      {message && (
        <div
          role="status"
          style={{
            marginTop: "1rem",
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
            marginTop: "1rem",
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

export default RenameConversation;
