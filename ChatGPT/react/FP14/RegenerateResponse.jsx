import React, { useState } from "react";
import api from "./api";
import "./RegenerateResponse.css";

function RegenerateResponse({
    conversationId,
    messageId,
    onRegenerated
}) {
    const [reply, setReply] = useState("");
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState("");

    async function handleRegenerate() {
        if (!conversationId || !messageId) {
            setError("Conversation ID and message ID are required.");
            return;
        }

        setLoading(true);
        setError("");
        setReply("");

        try {
            const response = await api.post(
                `/conversations/${conversationId}/messages/${messageId}/regenerate`
            );

            const parts = response.data.reply?.content?.parts || [];

            const replyText = parts
                .map((part) => {
                    if (typeof part === "string") {
                        return part;
                    }

                    return part?.text || "";
                })
                .join("\n");

            setReply(replyText);

            if (onRegenerated) {
                onRegenerated(response.data);
            }
        } catch (err) {
            setError(
                err.response?.data?.error ||
                "An error occurred while regenerating the response."
            );
        } finally {
            setLoading(false);
        }
    }

    return (
        <section className="regenerate-container">
            <button
                type="button"
                onClick={handleRegenerate}
                disabled={loading}
            >
                {loading ? "Regenerating..." : "Regenerate response"}
            </button>

            {error && (
                <div className="regenerate-error" role="alert">
                    {error}
                </div>
            )}

            {reply && (
                <div className="regenerated-reply">
                    <h3>New assistant response</h3>
                    <p>{reply}</p>
                </div>
            )}
        </section>
    );
}

export default RegenerateResponse;
