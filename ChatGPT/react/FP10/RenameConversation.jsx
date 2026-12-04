import React, { useState, useEffect } from "react";
import api from "./api";
import "./RenameConversation.css";

function RenameConversation({ conversation, onRenamed }) {

    const [title, setTitle] = useState("");
    const [error, setError] = useState("");
    const [message, setMessage] = useState("");
    const [loading, setLoading] = useState(false);

    // Pre-fill title when conversation prop changes
    useEffect(() => {

        if (conversation) {
            setTitle(conversation.title || "");
        }

    }, [conversation]);

    const handleSubmit = async (e) => {

        e.preventDefault();

        setError("");
        setMessage("");

        const trimmedTitle = title.trim();

        if (
            trimmedTitle.length < 1 ||
            trimmedTitle.length > 100
        ) {
            setError(
                "Title must contain between 1 and 100 characters."
            );
            return;
        }

        if (!conversation?.id) {
            setError("Conversation not found.");
            return;
        }

        setLoading(true);

        try {

            const response = await api.patch(
                `/conversations/${conversation.id}`,
                {
                    title: trimmedTitle
                }
            );

            const updatedConversation = response.data.conversation;

            setTitle(updatedConversation.title);
            setMessage(response.data.message);

            // Notify parent component
            if (typeof onRenamed === "function") {
                onRenamed(updatedConversation);
            }

        } catch (err) {

            setError(
                err.response?.data?.error ||
                "An unexpected error occurred while renaming the conversation."
            );

        } finally {

            setLoading(false);
        }
    };

    return (

        <div className="rename-conversation-container">

            <h2>Rename Conversation</h2>

            <form onSubmit={handleSubmit}>

                <div className="form-group">

                    <label htmlFor="conversation-title">
                        Conversation Title
                    </label>

                    <input
                        id="conversation-title"
                        type="text"
                        value={title}
                        onChange={(e) => setTitle(e.target.value)}
                        placeholder="Enter new conversation title"
                        maxLength={100}
                        required
                    />

                    <small>
                        {title.trim().length}/100 characters
                    </small>

                </div>

                <button
                    type="submit"
                    disabled={loading || !conversation}
                >
                    {loading ? "Saving..." : "Save Changes"}
                </button>

            </form>

            {message && (
                <p className="success-message">
                    {message}
                </p>
            )}

            {error && (
                <p className="error-message">
                    {error}
                </p>
            )}

        </div>
    );
}

export default RenameConversation;
