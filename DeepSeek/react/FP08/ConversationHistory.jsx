import { useEffect, useState } from "react";
import api from "./api";
function ConversationHistory() {
const [conversations, setConversations] = useState([]);
const [loading, setLoading] = useState(true);
const [error, setError] = useState("");
useEffect(() => {
let active = true;
const fetchConversations = async () => {
setLoading(true);
setError("");
try {
const response = await api.get("/conversations");
if (!active) return;
setConversations(response.data.conversations || []);
} catch (err) {
if (!active) return;
const message =
err.response?.data?.error?.message ||
err.message ||
"Unable to load conversations";
setError(message);
} finally {
if (active) setLoading(false);
}
};
fetchConversations();
return () => {
active = false;
};
}, []);
const formatDate = (value) => {
if (!value) return "";
const date = new Date(value);
return Number.isNaN(date.getTime()) ? value : date.toLocaleString();
};
if (loading) {
return <p>Loading conversations…</p>;
}
if (error) {
return <p role="alert">{error}</p>;
}
if (conversations.length === 0) {
return <p>No conversations yet.</p>;
}
return (
<ul>
{conversations.map((conversation) => (
<li key={conversation.id}>
<strong>{conversation.title || "Untitled"}</strong>
<span> — updated {formatDate(conversation.updated_at)}</span>
</li>
))}
</ul>
);
}
export default ConversationHistory;
