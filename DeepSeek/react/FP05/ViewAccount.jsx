// ViewAccount.jsx
import React, { useEffect, useState } from "react";
import api from "./api";
function ViewAccount() {
const [account, setAccount] = useState(null);
const [error, setError] = useState(null);
const [loading, setLoading] = useState(true);
useEffect(() => {
let cancelled = false;
const loadAccount = async () => {
setLoading(true);
setError(null);
try {
const response = await api.get("/account");
if (!cancelled) {
setAccount(response.data);
}
} catch (err) {
if (!cancelled) {
const message =
err.response && err.response.data && err.response.data.error
? err.response.data.error
: "Unexpected error";
setError(message);
}
} finally {
if (!cancelled) {
setLoading(false);
}
}
};
loadAccount();
return () => {
cancelled = true;
};
}, []);
if (loading) {
return <p>Loading...</p>;
}
if (error) {
return <p className="error">{error}</p>;
}
if (!account) {
return <p>No account data.</p>;
}
return (
<div className="account-details">
<h1>Account Details</h1>
{account.photo && (
<img src={account.photo} alt="Profile" width="120" height="120" />
)}
<p><strong>Name:</strong> {account.name}</p>
<p><strong>Username:</strong> {account.username}</p>
<p><strong>Email:</strong> {account.email}</p>
<p><strong>Date of birth:</strong> {account.date_birth}</p>
</div>
);
}
export default ViewAccount;
