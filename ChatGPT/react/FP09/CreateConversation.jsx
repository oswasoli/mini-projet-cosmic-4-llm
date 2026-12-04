import React, { useState } from "react";
import api from "./api";
import "./CreateConversation.css";

function CreateConversation({ onCreated }) {

    const [title, setTitle] = useState("");
    const [error, setError] = useState("");
    const [message, setMessage] = useState("");
    const [loading, setLoading] = useState(false);

    const handleSubmit = async (e) => {

        e.preventDefault();

        setError("");
        setMessage("");

        const trimmedTitle = title.trim();

        // Validate title before sending request
        if (
            trimmedTitle.length < 1 ||
            trimmedTitle.length > 100
        ) {
            setError(
                "Title must contain between 1 and 100 characters."
            );
            return;
        }

        setLoading(true);

        try {

            const response = await api.post(
                "/conversations",
                {
                    title: trimmedTitle
                }
            );

            const conversation = response.data.conversation;

            setMessage(response.data.message);
            setTitle("");

            // Notify parent component
            if (typeof onCreated === "function") {
                onCreated(conversation);
            }

        } catch (err) {

            setError(
                err.response?.data?.error ||
                "An unexpected error occurred while creating the conversation."
            );

        } finally {

            setLoading(false);
        }
    };

    return (

        <div className="create-conversation-container">

            <h2>Create a New Conversation</h2>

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
                        placeholder="Enter conversation title"
                        maxLength={100}
                        required
                    />

                    <small>
                        {title.trim().length}/100 characters
                    </small>

                </div>

                <button
                    type="submit"
                    disabled={loading}
                >
                    {loading ? "Creating..." : "Create Conversation"}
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

export default CreateConversation;
