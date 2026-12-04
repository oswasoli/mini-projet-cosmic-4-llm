// DeleteConversationButton.jsx
import React, { useState } from "react";
import { deleteConversation } from "./api";
export default function DeleteConversationButton({ conversationId, onDeleted }) {
const [loading, setLoading] = useState(false);
const [error, setError] = useState(null);
const handleDelete = async () => {
const confirmed = window.confirm(
"Are you sure you want to delete this conversation?"
);
if (!confirmed) return;
setLoading(true);
setError(null);
try {
await deleteConversation(conversationId);
if (onDeleted) onDeleted(conversationId);
} catch (err) {
const message =
err?.response?.data?.error ||
err?.response?.data?.message ||
"An unexpected error occurred";
setError(message);
} finally {
setLoading(false);
}
};
return (
<div className="delete-conversation">
<button
type="button"
onClick={handleDelete}
disabled={loading}
className="delete-button"
>
{loading ? "Deleting..." : "Delete"}
</button>
{error && (
<p role="alert" className="error-message">
{error}
</p>
)}
</div>
);
}
