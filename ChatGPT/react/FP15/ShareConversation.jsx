import React, { useState } from "react";
import api from "./api";
import "./ShareConversation.css";

function ShareConversation({ conversationId, onShared }) {
    const [sharedLink, setSharedLink] = useState("");
    const [acronym, setAcronym] = useState("");
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState("");

    async function handleShare() {
        if (!conversationId) {
            setError("Conversation ID is required.");
            return;
        }

        setLoading(true);
        setError("");
        setSharedLink("");
        setAcronym("");

        try {
            const response = await api.post(
                `/conversations/${conversationId}/share`
            );

            const sharedConversation =
                response.data.shared_conversation;

            setSharedLink(sharedConversation.link);
            setAcronym(sharedConversation.acronym);

            if (onShared) {
                onShared(sharedConversation);
            }
        } catch (err) {
            setError(
                err.response?.data?.error ||
                "An error occurred while sharing the conversation."
            );
        } finally {
            setLoading(false);
        }
    }

    return (
        <section className="share-container">
            <h2>Share conversation</h2>

            <button
                type="button"
                onClick={handleShare}
                disabled={loading}
            >
                {loading ? "Creating link..." : "Share conversation"}
            </button>

            {error && (
                <div className="share-error" role="alert">
                    {error}
                </div>
            )}

            {sharedLink && (
                <div className="share-result">
                    <h3>Conversation shared successfully</h3>

                    <p>
                        Sharing code: <strong>{acronym}</strong>
                    </p>

                    <label htmlFor="share-link">
                        Sharing link
                    </label>

                    <input
                        id="share-link"
                        type="text"
                        value={sharedLink}
                        readOnly
                        onFocus={(event) => event.target.select()}
                    />

                    <a
                        href={sharedLink}
                        target="_blank"
                        rel="noopener noreferrer"
                    >
                        Open sharing link
                    </a>
                </div>
            )}
        </section>
    );
}

export default ShareConversation;
