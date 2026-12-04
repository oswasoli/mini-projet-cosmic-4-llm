// MessageFeedback.jsx
import { useCallback, useState } from "react";
import api from "./api";
export default function MessageFeedback({
conversationId,
messageId,
initialRating = null,
}) {
const [rating, setRating] = useState(initialRating);
const [saving, setSaving] = useState(false);
const [error, setError] = useState(null);
const submitFeedback = useCallback(
async (value) => {
setError(null);
setSaving(true);
try {
const response = await api.post(
`/conversations/${conversationId}/messages/${messageId}/feedback`,
{ rating: value }
);
setRating(response.data.message.rating);
} catch (err) {
const serverMessage =
err.response?.data?.error ||
err.message ||
"Failed to save feedback";
setError(serverMessage);
} finally {
setSaving(false);
}
},
[conversationId, messageId]
);
return (
<div className="message-feedback">
<button
type="button"
aria-pressed={rating === "like"}
disabled={saving}
onClick={() => submitFeedback("like")}
className={rating === "like" ? "active" : ""}
>
Like
</button>
<button
type="button"
aria-pressed={rating === "dislike"}
disabled={saving}
onClick={() => submitFeedback("dislike")}
className={rating === "dislike" ? "active" : ""}
>
Dislike
</button>
{rating && <span className="saved-rating">Saved: {rating}</span>}
{saving && <span className="saving">Saving…</span>}
{error && (
<div className="error" role="alert">
{error}
</div>
)}
</div>
);
}
