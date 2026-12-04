import React, { useEffect, useState } from "react";
import api from "./api";
import "./SharedConversation.css";

function getMessages(mapping) {
    if (!mapping || typeof mapping !== "object") {
        return [];
    }

    const entries = Array.isArray(mapping)
        ? mapping
        : Object.entries(mapping).map(([key, value]) => ({
              id: value?.id || key,
              ...value
          }));

    return entries.filter(
        (node) => node && node.message && typeof node.message === "object"
    );
}

function getMessageContent(message) {
    const parts = message?.content?.parts;

    if (!Array.isArray(parts)) {
        return "";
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

                if (part.type === "file") {
                    return `Attached file: ${part.name || "File"}`;
                }

                return JSON.stringify(part);
            }

            return String(part ?? "");
        })
        .join("\n");
}

function SharedConversation({ acronym }) {
    const [conversation, setConversation] = useState(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState("");

    useEffect(() => {
        let active = true;

        async function fetchSharedConversation() {
            setLoading(true);
            setError("");
            setConversation(null);

            if (!acronym || !acronym.trim()) {
                setError("Sharing acronym is required.");
                setLoading(false);
                return;
            }

            try {
                const response = await api.get(
                    `/shared/${encodeURIComponent(acronym.trim())}`
                );

                if (active) {
                    setConversation(
                        response.data.shared_conversation.conversation
                    );
                }
            } catch (err) {
                if (active) {
                    setError(
                        err.response?.data?.error ||
                        "Unable to retrieve shared conversation."
                    );
                }
            } finally {
                if (active) {
                    setLoading(false);
                }
            }
        }

        fetchSharedConversation();

        return () => {
            active = false;
        };
    }, [acronym]);

    if (loading) {
        return (
            <p className="shared-status">
                Loading shared conversation...
            </p>
        );
    }

    if (error) {
        return (
            <div className="shared-error" role="alert">
                {error}
            </div>
        );
    }

    if (!conversation) {
        return (
            <p className="shared-status">
                Shared conversation not found.
            </p>
        );
    }

    const messages = getMessages(conversation.mapping);

    return (
        <section className="shared-conversation">
            <div className="shared-header">
                <h2>{conversation.title || "Shared conversation"}</h2>
                <span className="read-only-label">Read only</span>
            </div>

            <div className="shared-metadata">
                {conversation.created_at && (
                    <p>
                        Created:{" "}
                        {new Date(
                            conversation.created_at
                        ).toLocaleString()}
                    </p>
                )}

                {conversation.updated_at && (
                    <p>
                        Updated:{" "}
                        {new Date(
                            conversation.updated_at
                        ).toLocaleString()}
                    </p>
                )}
            </div>

            <div className="shared-messages">
                {messages.length === 0 ? (
                    <p className="shared-status">
                        No messages in this conversation.
                    </p>
                ) : (
                    messages.map((node, index) => {
                        const message = node.message;
                        const role =
                            message.author?.role || "unknown";
                        const authorName = message.author?.name;
                        const messageId =
                            message.id || node.id || index;

                        return (
                            <article
                                className={`shared-message message-${role}`}
                                key={String(messageId)}
                            >
                                <div className="shared-message-header">
                                    <strong>{role}</strong>

                                    {authorName && (
                                        <span>{authorName}</span>
                                    )}
                                </div>

                                <p className="shared-message-content">
                                    {getMessageContent(message) ||
                                        "No message content."}
                                </p>

                                {message.created_at && (
                                    <small>
                                        {new Date(
                                            message.created_at
                                        ).toLocaleString()}
                                    </small>
                                )}
                            </article>
                        );
                    })
                )}
            </div>
        </section>
    );
}

export default SharedConversation;
