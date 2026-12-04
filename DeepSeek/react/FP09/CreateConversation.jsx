import { useState } from "react";
import api from "./api";
export default function CreateConversation({ onCreated }) {
const [title, setTitle] = useState("");
const [error, setError] = useState("");
const [submitting, setSubmitting] = useState(false);
const handleSubmit = async (e) => {
e.preventDefault();
setError("");
setSubmitting(true);
try {
const { data } = await api.post("/conversations", { title });
setTitle("");
onCreated?.(data.conversation);
} catch (err) {
setError(err.response?.data?.error || "Unexpected error");
} finally {
setSubmitting(false);
}
};
return (
<form onSubmit={handleSubmit}>
<label htmlFor="title">Title</label>
<input
id="title"
value={title}
maxLength={100}
onChange={(e) => setTitle(e.target.value)}
disabled={submitting}
/>
{error && <p role="alert">{error}</p>}
<button type="submit" disabled={submitting || title.trim().length === 0}>
{submitting ? "Creating…" : "Create"}
</button>
</form>
);
}
