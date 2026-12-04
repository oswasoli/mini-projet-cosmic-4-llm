import React, { useState } from "react";
import api from "./api";

const ResponseFeedback = ({ conversationId, messageId, initialRating, onFeedbackSaved }) => {
  const [savedRating, setSavedRating] = useState(initialRating || "");
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const handleFeedback = async (rating) => {
    setMessage("");
    setError("");

    if (!conversationId || !messageId) {
      setError("Conversation or message not found");
      return;
    }

    setLoading(true);

    try {
      const response = await api.post(
        `/conversations/${conversationId}/messages/${messageId}/feedback`,
        { rating }
      );

      const feedbackObj = response.data?.feedback || null;
      const persistedRating = feedbackObj?.rating || rating;
      const serverMessage = response.data?.message || "Feedback saved successfully";

      setSavedRating(persistedRating);
      setMessage(serverMessage);

      if (typeof onFeedbackSaved === "function") {
        onFeedbackSaved(feedbackObj);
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
    <div style={{ maxWidth: "460px", margin: "1rem auto", fontFamily: "sans-serif" }}>
      <div style={{ display: "flex", gap: "0.5rem", alignItems: "center" }}>
        <button
          type="button"
          onClick={() => handleFeedback("like")}
          disabled={loading}
          style={{
            padding: "0.45rem 0.9rem",
            cursor: "pointer",
            borderRadius: "4px",
            border: "1px solid #1e7e34",
            backgroundColor: savedRating === "like" ? "#1e7e34" : "#ffffff",
            color: savedRating === "like" ? "#ffffff" : "#1e7e34",
          }}
        >
          Like
        </button>

        <button
          type="button"
          onClick={() => handleFeedback("dislike")}
          disabled={loading}
          style={{
            padding: "0.45rem 0.9rem",
            cursor: "pointer",
            borderRadius: "4px",
            border: "1px solid #c5221f",
            backgroundColor: savedRating === "dislike" ? "#c5221f" : "#ffffff",
            color: savedRating === "dislike" ? "#ffffff" : "#c5221f",
          }}
        >
          Dislike
        </button>

        {savedRating && (
          <span style={{ marginLeft: "0.5rem", fontSize: "0.9rem" }}>
            <strong>Rating:</strong> {savedRating}
          </span>
        )}
      </div>

      {message && (
        <div
          role="status"
          style={{
            marginTop: "0.75rem",
            padding: "0.65rem 0.75rem",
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
            padding: "0.65rem 0.75rem",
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

export default ResponseFeedback;
