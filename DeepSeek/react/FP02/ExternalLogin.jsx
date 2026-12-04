// ExternalLogin.jsx
import React, { useState } from "react";
import { externalLogin } from "./api";
export default function ExternalLogin({ getExternalToken }) {
const [user, setUser] = useState(null);
const [error, setError] = useState(null);
const [loading, setLoading] = useState(false);
const handleLogin = async () => {
setError(null);
setLoading(true);
try {
const externalToken = await getExternalToken();
if (!externalToken) {
setError("No external token provided");
return;
}
const data = await externalLogin(externalToken);
setUser(data.user);
} catch (err) {
const message =
err?.response?.data?.message ||
err?.message ||
"Unexpected error during login";
setError(message);
} finally {
setLoading(false);
}
};
return (
<div>
<button onClick={handleLogin} disabled={loading}>
{loading ? "Logging in..." : "Login with external app"}
</button>
{user && (
<p>
Welcome, <strong>{user.name || user.username}</strong>
</p>
)}
{error && <p style={{ color: "red" }}>{error}</p>}
</div>
);
}
