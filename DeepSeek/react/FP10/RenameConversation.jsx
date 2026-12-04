// RenameConversation.jsx
import React, { useState, useEffect } from 'react';
import api from './api';
function RenameConversation({ conversation, onRenamed }) {
const [title, setTitle] = useState(conversation ? conversation.title : '');
const [error, setError] = useState('');
const [success, setSuccess] = useState('');
const [loading, setLoading] = useState(false);
useEffect(() => {
setTitle(conversation ? conversation.title : '');
setError('');
setSuccess('');
}, [conversation]);
const handleSubmit = async (event) => {
event.preventDefault();
if (!conversation) {
return;
}
const trimmed = title.trim();
if (!trimmed) {
setError('Invalid title');
setSuccess('');
return;
}
setLoading(true);
setError('');
setSuccess('');
try {
const response = await api.patch(
`/conversations/${conversation.id}`,
{ title: trimmed }
);
setSuccess(response.data.message || 'Conversation renamed');
if (onRenamed) {
onRenamed({ ...conversation, title: trimmed });
}
} catch (err) {
if (err.response && err.response.data && err.response.data.error) {
setError(err.response.data.error);
} else {
setError('Unexpected error');
}
} finally {
setLoading(false);
}
};
if (!conversation) {
return <div>No conversation selected.</div>;
}
return (
<form onSubmit={handleSubmit}>
<label htmlFor="conversation-title">Title</label>
<input
id="conversation-title"
type="text"
value={title}
onChange={(e) => setTitle(e.target.value)}
disabled={loading}
/>
<button type="submit" disabled={loading}>
{loading ? 'Saving...' : 'Rename'}
</button>
{error && <div className="error">{error}</div>}
{success && <div className="success">{success}</div>}
</form>
);
}
export default RenameConversation;
