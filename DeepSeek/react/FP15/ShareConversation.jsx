// ShareConversation.jsx
import React, { useCallback, useState } from "react";
import api from "./api";
function ShareConversation({ conversationId }) {
const [shared, setShared] = useState(null);
const [error, setError] = useState("");
const [loading, setLoading] = useState(false);
const handleShare = useCallback(async () => {
setError("");
setShared(null);
setLoading(true);
try {
const response = await api.post(`/conversations/${conversationId}/share`);
setShared(response.data);
} catch (err) {
const message =
err.response && err.response.data && err.response.data.error
? err.response.data.error
: "Unable to share conversation";
setError(message);
} finally {
setLoading(false);
}
}, [conversationId]);
return (
<div className="share-conversation">
<button type="button" onClick={handleShare} disabled={loading}>
{loading ? "Sharing..." : "Share conversation"}
</button>
{shared && (
<div className="share-result">
<p>Share link:</p>
<a href={shared.link} target="_blank" rel="noopener noreferrer">
{shared.link}
</a>
<p>Acronym: {shared.acronym}</p>
</div>
)}
{error && <p className="error-message">{error}</p>}
</div>
);
}
export default ShareConversation;
