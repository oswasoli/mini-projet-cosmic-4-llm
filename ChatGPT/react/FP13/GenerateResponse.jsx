import React, { useState } from "react";
import api from "./api";
import "./GenerateResponse.css";

function readFileContent(file) {
    return new Promise((resolve, reject) => {
        const reader = new FileReader();

        reader.onload = () => resolve(reader.result);
        reader.onerror = () => reject(new Error("Unable to read the selected file"));

        reader.readAsText(file);
    });
}

function GenerateResponse({ conversationId, parentId = null, onGenerated }) {
    const [text, setText] = useState("");
    const [file, setFile] = useState(null);
    const [reply, setReply] = useState("");
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState("");

    function handleFileChange(event) {
        const selectedFile = event.target.files?.[0] || null;

        setError("");
        setFile(selectedFile);
    }

    async function handleSubmit(event) {
        event.preventDefault();

        setError("");
        setReply("");

        if (!text.trim()) {
            setError("Text cannot be empty.");
            return;
        }

        if (!conversationId) {
            setError("Conversation ID is required.");
            return;
        }

        let fileData = null;

        if (file) {
            const extension = file.name
                .substring(file.name.lastIndexOf("."))
                .toLowerCase();

            if (![".txt", ".md", ".csv"].includes(extension)) {
                setError("Only .txt, .md and .csv files are allowed.");
                return;
            }

            try {
                const content = await readFileContent(file);

                if (content.length > 20000) {
                    setError("File content must not exceed 20000 characters.");
                    return;
                }

                fileData = {
                    name: file.name,
                    content
                };
            } catch (err) {
                setError(err.message || "Unable to read the selected file.");
                return;
            }
        }

        const payload = {
            text: text.trim(),
            file: fileData,
            parent: parentId
        };

        setLoading(true);

        try {
            const response = await api.post(
                `/conversations/${conversationId}/messages`,
                payload
            );

            const generatedReply = response.data.reply;
            const parts = generatedReply?.content?.parts || [];

            const replyText = parts
                .map((part) => {
                    if (typeof part === "string") {
                        return part;
                    }

                    return part?.text || "";
                })
                .join("\n");

            setReply(replyText);
            setText("");
            setFile(null);

            const fileInput = document.getElementById("response-file");

            if (fileInput) {
                fileInput.value = "";
            }

            if (onGenerated) {
                onGenerated(response.data);
            }
        } catch (err) {
            setError(
                err.response?.data?.error ||
                "An error occurred while generating the response."
            );
        } finally {
            setLoading(false);
        }
    }

    return (
        <section className="generate-response-container">
            <h2>Generate response</h2>

            <form onSubmit={handleSubmit}>
                <label htmlFor="message-text">
                    Your message
                </label>

                <textarea
                    id="message-text"
                    value={text}
                    onChange={(event) => setText(event.target.value)}
                    placeholder="Write your message..."
                    rows={6}
                    required
                    disabled={loading}
                />

                <label htmlFor="response-file">
                    Attach a file (optional)
                </label>

                <input
                    id="response-file"
                    type="file"
                    accept=".txt,.md,.csv"
                    onChange={handleFileChange}
                    disabled={loading}
                />

                {file && (
                    <p className="selected-file">
                        Selected file: {file.name}
                    </p>
                )}

                {error && (
                    <div className="response-error" role="alert">
                        {error}
                    </div>
                )}

                <button type="submit" disabled={loading}>
                    {loading ? "Generating..." : "Generate response"}
                </button>
            </form>

            {reply && (
                <div className="generated-reply">
                    <h3>Assistant response</h3>
                    <p>{reply}</p>
                </div>
            )}
        </section>
    );
}

export default GenerateResponse;
