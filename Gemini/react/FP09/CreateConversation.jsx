import React, { useState } from "react";
import api from "./api";

const CreateConversation = ({ onCreated }) => {
  const [title, setTitle] = useState("");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setMessage("");
    setError("");
    setLoading(true);

    try {
      const response = await api.post("/conversations", { title });
      const createdConv = response.data?.conversation || null;
      const serverMessage = response.data?.message || "Conversation created successfully";

      setMessage(serverMessage);
      setTitle("");

      if (typeof onCreated === "function") {
        onCreated(createdConv);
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
      <h2>New Conversation</h2>

      <form onSubmit={handleSubmit} noValidate>
        <div style={{ marginBottom: "0.75rem" }}>
          <label htmlFor="conversationTitle" style={{ display: "block", marginBottom: "0.25rem" }}>
            Title
          </label>
          <input
            id="conversationTitle"
            type="text"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="Enter conversation title"
            style={{ width: "100%", padding: "0.5rem", boxSizing: "border-box" }}
          />
        </div>

        <button
          type="submit"
          disabled={loading}
          style={{ width: "100%", padding: "0.6rem", cursor: "pointer" }}
        >
          {loading ? "Creating..." : "Create Conversation"}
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

export default CreateConversation;
