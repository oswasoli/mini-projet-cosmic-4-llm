import React, { useState } from "react";
import api from "./api";

const readFileAsText = (file) =>
  new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(String(reader.result || ""));
    reader.onerror = () => reject(new Error("Failed to read file"));
    reader.readAsText(file);
  });

const extractReplyText = (replyObj) => {
  const parts = replyObj?.content?.parts;
  if (!Array.isArray(parts)) {
    return "";
  }
  return parts
    .map((part) => (typeof part === "string" ? part : JSON.stringify(part)))
    .join("");
};

const GenerateResponse = ({ conversationId, parentId, onGenerated }) => {
  const [text, setText] = useState("");
  const [selectedFile, setSelectedFile] = useState(null);
  const [reply, setReply] = useState(null);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setMessage("");
    setError("");
    setReply(null);

    if (!conversationId) {
      setError("Conversation ID is required");
      return;
    }

    setLoading(true);

    try {
      let filePayload = undefined;
      if (selectedFile) {
        const content = await readFileAsText(selectedFile);
        filePayload = {
          name: selectedFile.name,
          content,
        };
      }

      const payload = {
        text,
        ...(filePayload ? { file: filePayload } : {}),
        ...(parentId ? { parent: parentId } : {}),
      };

      const response = await api.post(
        `/conversations/${conversationId}/messages`,
        payload
      );

      const serverReply = response.data?.reply || null;
      const serverMessage = response.data?.message || "Response generated successfully";

      setReply(serverReply);
      setMessage(serverMessage);
      setText("");
      setSelectedFile(null);

      if (typeof onGenerated === "function") {
        onGenerated(response.data);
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
    <div style={{ maxWidth: "600px", margin: "2rem auto", fontFamily: "sans-serif" }}>
      <h2>Generate Response</h2>

      <form onSubmit={handleSubmit} noValidate>
        <div style={{ marginBottom: "0.75rem" }}>
          <label htmlFor="promptText" style={{ display: "block", marginBottom: "0.25rem" }}>
            Prompt
          </label>
          <textarea
            id="promptText"
            rows={4}
            value={text}
            onChange={(e) => setText(e.target.value)}
            placeholder="Enter your message..."
            style={{ width: "100%", padding: "0.5rem", boxSizing: "border-box" }}
          />
        </div>

        <div style={{ marginBottom: "1rem" }}>
          <label htmlFor="attachmentFile" style={{ display: "block", marginBottom: "0.25rem" }}>
            Optional File (.txt, .md, .csv)
          </label>
          <input
            id="attachmentFile"
            type="file"
            accept=".txt,.md,.csv,text/plain,text/markdown,text/csv"
            onChange={(e) => setSelectedFile(e.target.files?.[0] || null)}
          />
        </div>

        <button
          type="submit"
          disabled={loading}
          style={{ width: "100%", padding: "0.6rem", cursor: "pointer" }}
        >
          {loading ? "Generating..." : "Send"}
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

      {reply && (
        <div
          style={{
            marginTop: "1rem",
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

export default GenerateResponse;
