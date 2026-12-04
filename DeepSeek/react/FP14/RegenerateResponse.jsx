import React, { useCallback, useState } from "react";
import { regenerateResponse } from "./api";
function RegenerateResponse({ conversationId, messageId, onRegenerated }) {
const [loading, setLoading] = useState(false);
const [error, setError] = useState(null);
const [newReply, setNewReply] = useState(null);
const handleRegenerate = useCallback(async () => {
setLoading(true);
setError(null);
try {
const data = await regenerateResponse(conversationId, messageId);
setNewReply(data.message);
if (onRegenerated) {
onRegenerated(data.message);
}
} catch (err) {
const message =
err?.response?.data?.error || err?.message || "Unexpected error";
setError(message);
} finally {
setLoading(false);
}
}, [conversationId, messageId, onRegenerated]);
return (
<div className="regenerate-response">
<button
type="button"
onClick={handleRegenerate}
disabled={loading || !conversationId || !messageId}
>
{loading ? "Regenerating..." : "Regenerate response"}
</button>
{error && (
<div className="error" role="alert">
{error}
</div>
)}
{newReply && (
<div className="new-reply">
{(newReply.content?.parts || []).map((part, index) => (
<p key={index}>{part}</p>
))}
</div>
)}
</div>
);
}
export default RegenerateResponse;
