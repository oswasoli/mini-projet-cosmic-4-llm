import React, { useCallback, useState } from "react";
import { postConversationMessage } from "./api";
export default function GenerateResponse({ conversationId }) {
const [text, setText] = useState("");
const [file, setFile] = useState(null);
const [reply, setReply] = useState(null);
const [error, setError] = useState(null);
const [loading, setLoading] = useState(false);
const readFile = (selected) =>
new Promise((resolve, reject) => {
const reader = new FileReader();
reader.onload = () => resolve(String(reader.result || ""));
reader.onerror = () => reject(new Error("File read failed"));
reader.readAsText(selected);
});
const handleFileChange = (event) => {
setFile(event.target.files?.[0] || null);
};
const handleSubmit = useCallback(
async (event) => {
event.preventDefault();
setError(null);
setReply(null);
if (!text.trim()) {
setError("Text must not be empty");
return;
}
let filePayload = null;
if (file) {
try {
const content = await readFile(file);
filePayload = { name: file.name, content };
} catch (readErr) {
setError("File read failed");
return;
}
}
setLoading(true);
try {
const response = await postConversationMessage(conversationId, {
text: text.trim(),
file: filePayload,
});
setReply(response.data.message);
setText("");
setFile(null);
} catch (err) {
const message =
err?.response?.data?.error || "Unexpected error, please retry";
setError(message);
} finally {
setLoading(false);
}
},
[conversationId, text, file]
);
return (
<div className="generate-response">
<form onSubmit={handleSubmit}>
<textarea
value={text}
onChange={(e) => setText(e.target.value)}
placeholder="Votre message..."
rows={4}
disabled={loading}
/>
<input
type="file"
accept=".txt,.md,.csv"
onChange={handleFileChange}
disabled={loading}
/>
<button type="submit" disabled={loading}>
{loading ? "Envoi..." : "Envoyer"}
</button>
</form>
{error && <div className="error">{error}</div>}
{reply && (
<div className="reply">
<h4>{reply.author?.name || "Assistant"}</h4>
<p>{reply.content?.parts?.join("\n")}</p>
</div>
)}
</div>
);
}
