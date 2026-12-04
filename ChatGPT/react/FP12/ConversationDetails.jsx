import React, { useEffect, useState } from "react";
import api from "./api";
import "./ConversationDetails.css";

function getMappingEntries(mapping) {
    if (!mapping) {
        return [];
    }

    if (Array.isArray(mapping)) {
        return mapping;
    }

    if (typeof mapping === "object") {
        return Object.entries(mapping).map(([key, value]) => ({
            id: value?.id || key,
            ...value
        }));
    }

    return [];
}

function getMessageText(message) {
    if (!message || !message.content) {
        return "";
    }

    const parts = message.content.parts;

    if (!Array.isArray(parts)) {
        return parts == null ? "" : String(parts);
    }

    return parts
        .map((part) => {
            if (typeof part === "string") {
                return part;
            }

            if (part && typeof part === "object") {
                if (typeof part.text === "string") {
                    return part.text;
                }

                return JSON.stringify(part);
            }

            return String(part ?? "");
        })
        .join("\n");
}

function ConversationDetails({ conversationId }) {
    const [conversation, setConversation] = useState(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState("");

    useEffect(() => {
        let active = true;

        async function fetchConversation() {
            setLoading(true);
            setError("");
            setConversation(null);

            try {
                const response = await api.get(
                    `/conversations/${conversationId}`
                );

                if (active) {
                    setConversation(response.data.conversation);
                }
            } catch (err) {
                if (active) {
                    setError(
                        err.response?.data?.error ||
                        "Unable to retrieve conversation."
                    );
                }
            } finally {
                if (active) {
                    setLoading(false);
                }
            }
        }

        if (conversationId) {
            fetchConversation();
        } else {
            setError("Conversation ID is required.");
            setLoading(false);
        }

        return () => {
            active = false;
        };
    }, [conversationId]);

    if (loading) {
        return <p className="conversation-status">Loading conversation...</p>;
    }

    if (error) {
        return (
            <div className="conversation-error" role="alert">
                {error}
            </div>
        );
    }

    if (!conversation) {
        return (
            <p className="conversation-status">
                Conversation not found.
            </p>
        );
    }

    const messages = getMappingEntries(conversation.mapping);

    return (
        <section className="conversation-container">
            <h2>{conversation.title}</h2>

            <div className="conversation-metadata">
                <p>
                    Created:{" "}
                    {conversation.created_at
                        ? new Date(conversation.created_at).toLocaleString()
                        : "Unavailable"}
                </p>

                <p>
                    Updated:{" "}
                    {conversation.updated_at
                        ? new Date(conversation.updated_at).toLocaleString()
                        : "Unavailable"}
                </p>
            </div>

            <div className="conversation-messages">
                {messages.length === 0 ? (
                    <p className="conversation-status">
                        No messages in this conversation.
                    </p>
                ) : (
                    messages.map((item, index) => {
                        const message = item?.message;
                        const role = message?.author?.role || "unknown";
                        const authorName = message?.author?.name;
                        const messageId = message?.id || item?.id || index;

                        return (
                            <article
                                className={`message-card message-${role}`}
                                key={String(messageId)}
                            >
                                <div className="message-header">
                                    <strong>{role}</strong>
                                    {authorName && <span>{authorName}</span>}
                                </div>

                                <p className="message-content">
                                    {getMessageText(message) ||
                                        "No message content."}
                                </p>

                                <small>
                                    {message?.created_at
                                        ? new Date(
                                              message.created_at
                                          ).toLocaleString()
                                        : ""}
                                </small>
                            </article>
                        );
                    })
                )}
            </div>
        </section>
    );
}

export default ConversationDetails;
