// GetSharedConversation.jsx
import React, { useCallback, useEffect, useState } from "react";
import { getSharedConversation } from "./api";
function extractErrorMessage(err) {
const data = err && err.response && err.response.data;
if (data && data.error && data.error.message) {
return data.error.message;
}
if (data && typeof data.message === "string") {
return data.message;
}
if (err && err.message) {
return err.message;
}
return "An unexpected error occurred.";
}
function renderMessage(message) {
if (!message) {
return null;
}
const parts = (message.content && message.content.parts) || [];
return parts.map((part, index) => (
<p key={`${message.id}-${index}`} className="message-part">
{typeof part === "string" ? part : JSON.stringify(part)}
</p>
));
}
function renderMapping(mapping) {
if (!mapping) {
return null;
}
const entries = Object.values(mapping).filter(Boolean);
return entries.map((node) => (
<div key={node.id} className="mapping-node">
{node.message && (
<div className={`message message-${node.message.author?.role || "unknown"}`}>
<div className="message-author">
{node.message.author?.name || node.message.author?.role || "unknown"}
</div>
{renderMessage(node.message)}
</div>
)}
</div>
));
}
export default function GetSharedConversation({ acronym }) {
const [state, setState] = useState({
loading: true,
error: null,
data: null,
});
const load = useCallback(async () => {
if (!acronym) {
setState({ loading: false, error: "No shared conversation acronym provided.", data: null });
return;
}
setState({ loading: true, error: null, data: null });
try {
const response = await getSharedConversation(acronym);
setState({ loading: false, error: null, data: response.data });
} catch (err) {
setState({ loading: false, error: extractErrorMessage(err), data: null });
}
}, [acronym]);
useEffect(() => {
load();
}, [load]);
if (state.loading) {
return <div className="shared-loading">Loading shared conversation…</div>;
}
if (state.error) {
return (
<div className="shared-error" role="alert">
{state.error}
<button type="button" onClick={load} className="retry-button">
Retry
</button>
</div>
);
}
const conversation = state.data && state.data.conversation;
if (!conversation) {
return <div className="shared-empty">No conversation data available.</div>;
}
return (
<div className="shared-conversation">
<header className="shared-header">
<h2 className="shared-title">{conversation.title || "Shared conversation"}</h2>
<span className="shared-readonly-badge">Read-only</span>
</header>
<main className="shared-mapping">{renderMapping(conversation.mapping)}</main>
</div>
);
}
