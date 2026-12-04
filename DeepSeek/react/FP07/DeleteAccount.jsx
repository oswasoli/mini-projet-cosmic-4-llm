// DeleteAccount.jsx
import React, { useState } from 'react';
import { deleteAccount } from './api';
export default function DeleteAccount() {
const [password, setPassword] = useState('');
const [confirmed, setConfirmed] = useState(false);
const [error, setError] = useState('');
const [message, setMessage] = useState('');
const [loading, setLoading] = useState(false);
const handleSubmit = async (e) => {
e.preventDefault();
setError('');
setMessage('');
if (!password) {
setError('Incorrect password');
return;
}
if (!confirmed) {
setError('Confirmation required');
return;
}
setLoading(true);
try {
const response = await deleteAccount(password);
setMessage(response.data.message || 'Account deleted');
localStorage.removeItem('token');
setPassword('');
setConfirmed(false);
} catch (err) {
const serverError =
err.response && err.response.data && err.response.data.error
? err.response.data.error
: 'Unexpected error';
setError(serverError);
} finally {
setLoading(false);
}
};
return (
<div className="delete-account">
<h2>Delete account</h2>
<form onSubmit={handleSubmit}>
<div>
<label htmlFor="password">Password</label>
<input
id="password"
type="password"
value={password}
onChange={(e) => setPassword(e.target.value)}
disabled={loading}
/>
</div>
<div>
<label>
<input
type="checkbox"
checked={confirmed}
onChange={(e) => setConfirmed(e.target.checked)}
disabled={loading}
/>
I confirm I want to delete my account
</label>
</div>
<button type="submit" disabled={loading}>
{loading ? 'Deleting...' : 'Delete account'}
</button>
</form>
{error && <p className="error">{error}</p>}
{message && <p className="message">{message}</p>}
</div>
);
}
