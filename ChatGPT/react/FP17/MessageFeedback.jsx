import React, { useState } from "react";
import api from "./api";

function MessageFeedback({
    conversationId,
    messageId,
    initialRating = null
}) {
    const [rating, setRating] = useState(initialRating);
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState("");
    const [success, setSuccess] = useState("");

    const submitFeedback = async (selectedRating) => {
        if (!conversationId || !messageId) {
            setError("Conversation or message not found");
            return;
        }

        setLoading(true);
        setError("");
        setSuccess("");

        try {
            const response = await api.post(
                `/conversations/${conversationId}/messages/${messageId}/feedback`,
                {
                    rating: selectedRating
                }
            );

            setRating(response.data.feedback.rating);
            setSuccess(response.data.message);

        } catch (err) {
            setError(
                err.response?.data?.error ||
                "Unable to save feedback"
            );
        } finally {
            setLoading(false);
        }
    };

    return (
        <div className="message-feedback">
            <div className="feedback-buttons">
                <button
                    type="button"
                    onClick={() => submitFeedback("like")}
                    disabled={loading}
                    className={rating === "like" ? "selected" : ""}
                    aria-pressed={rating === "like"}
                >
                    👍 Like
                </button>

                <button
                    type="button"
                    onClick={() => submitFeedback("dislike")}
                    disabled={loading}
                    className={rating === "dislike" ? "selected" : ""}
                    aria-pressed={rating === "dislike"}
                >
                    👎 Dislike
                </button>
            </div>

            {loading && (
                <p className="feedback-loading">
                    Saving feedback...
                </p>
            )}

            {rating && (
                <p className="feedback-rating">
                    Saved rating: {rating}
                </p>
            )}

            {success && (
                <p className="feedback-success">
                    {success}
                </p>
            )}

            {error && (
                <p className="feedback-error" role="alert">
                    {error}
                </p>
            )}
        </div>
    );
}

export default MessageFeedback;
