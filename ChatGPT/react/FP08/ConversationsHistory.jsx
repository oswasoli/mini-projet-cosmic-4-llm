import React, { useState, useEffect } from "react";
import api from "./api";
import "./ConversationsHistory.css";

function ConversationsHistory() {

    const [conversations, setConversations] = useState([]);
    const [error, setError] = useState("");
    const [message, setMessage] = useState("");
    const [loading, setLoading] = useState(true);

    // Format conversation update date
    const formatDate = (dateValue) => {

        if (!dateValue) {
            return "Date unavailable";
        }

        const date = new Date(dateValue);

        if (Number.isNaN(date.getTime())) {
            return "Invalid date";
        }

        return date.toLocaleString();
    };

    // Retrieve conversation history
    const fetchConversations = async () => {

        setLoading(true);
        setError("");
        setMessage("");

        try {

            const response = await api.get("/conversations");

            setConversations(
                response.data.conversations || []
            );

            setMessage(response.data.message || "");

        } catch (err) {

            setError(
                err.response?.data?.error ||
                "An unexpected error occurred while retrieving conversations."
            );

        } finally {

            setLoading(false);
        }
    };

    // Load history when component mounts
    useEffect(() => {

        fetchConversations();

    }, []);

    return (

        <div className="history-container">

            <h2>My Conversations</h2>

            {loading && (
                <p className="loading-message">
                    Loading conversations...
                </p>
            )}

            {error && (
                <p className="error-message">
                    {error}
                </p>
            )}

            {!loading && !error && conversations.length === 0 && (
                <p className="empty-message">
                    {message || "No conversations found."}
                </p>
            )}

            {!loading && conversations.length > 0 && (

                <div className="conversation-list">

                    {conversations.map((conversation) => (

                        <div
                            className="conversation-item"
                            key={conversation.id}
                        >

                            <h3>
                                {conversation.title || "Untitled conversation"}
                            </h3>

                            <p>
                                <strong>Last updated:</strong>{" "}
                                {formatDate(conversation.updated_at)}
                            </p>

                        </div>

                    ))}

                </div>
            )}

        </div>
    );
}

export default ConversationsHistory;
