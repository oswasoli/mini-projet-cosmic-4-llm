import React, { useState } from "react";
import api from "./api";
import "./DeleteConversation.css";

function DeleteConversation({ conversation, onDeleted }) {

    const [error, setError] = useState("");
    const [message, setMessage] = useState("");
    const [loading, setLoading] = useState(false);

    const handleDelete = async () => {

        setError("");
        setMessage("");

        if (!conversation?.id) {
            setError("Conversation not found.");
            return;
        }

        // Ask for confirmation before deletion
        const confirmed = window.confirm(
            `Are you sure you want to delete "${conversation.title}"?`
        );

        if (!confirmed) {
            return;
        }

        setLoading(true);

        try {

            const response = await api.delete(
                `/conversations/${conversation.id}`
            );

            setMessage(response.data.message);

            // Notify parent component
            if (typeof onDeleted === "function") {
                onDeleted(conversation.id);
            }

        } catch (err) {

            setError(
                err.response?.data?.error ||
                "An unexpected error occurred while deleting the conversation."
            );

        } finally {

            setLoading(false);
        }
    };

    return (

        <div className="delete-conversation-container">

            <h2>Delete Conversation</h2>

            {conversation ? (

                <div className="conversation-info">

                    <p>
                        <strong>Title:</strong> {conversation.title}
                    </p>

                    <p>
                        <strong>Created:</strong>{" "}
                        {conversation.created_at
                            ? new Date(
                                conversation.created_at
                            ).toLocaleString()
                            : "Not available"}
                    </p>

                    <button
                        type="button"
                        onClick={handleDelete}
                        disabled={loading}
                    >
                        {loading
                            ? "Deleting..."
                            : "Delete Conversation"}
                    </button>

                </div>

            ) : (

                <p>No conversation selected.</p>

            )}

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

export default DeleteConversation;
