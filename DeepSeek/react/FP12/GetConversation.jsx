// GetConversation.jsx
import { useCallback, useEffect, useState } from "react";
import { getConversation } from "./api";
export default function GetConversation({ id }) {
const [conversation, setConversation] = useState(null);
const [error, setError] = useState("");
const [loading, setLoading] = useState(false);
const load = useCallback(async () => {
setLoading(true);
setError("");
try {
const data = await getConversation(id);
setConversation(data.conversation);
} catch (err) {
const message =
err?.response?.data?.error?.message ||
"Unexpected error while loading conversation";
setError(message);
setConversation(null);
} finally {
setLoading(false);
}
}, [id]);
useEffect(() => {
load();
}, [load]);
if (loading) {
return <div>Loading…</div>;
}
if (error) {
return <div className="error">{error}</div>;
}
if (!conversation) {
return null;
}
return (
<section>
<h2>{conversation.title}</h2>
<ul>
{conversation.mapping.map((entry) => (
<li key={entry.id}>
<strong>{entry.message?.author?.role}</strong>
<span> : </span>
<span>
{(entry.message?.content?.parts || []).join(" ")}
</span>
</li>
))}
</ul>
</section>
);
}
