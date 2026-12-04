// EditAccount.jsx
import React, { useState } from "react";
import api from "./api";
const toDateInput = (value) => {
if (!value) return "";
const d = new Date(value);
if (Number.isNaN(d.getTime())) return "";
return d.toISOString().slice(0, 10);
};
const fileToBase64 = (file) =>
new Promise((resolve, reject) => {
const reader = new FileReader();
reader.onload = () => resolve(reader.result);
reader.onerror = reject;
reader.readAsDataURL(file);
});
export default function EditAccount({ user, onSaved }) {
const [form, setForm] = useState({
name: user?.name || "",
username: user?.username || "",
email: user?.email || "",
password: "",
confirm_password: "",
date_birth: toDateInput(user?.date_birth),
photo: user?.photo || "",
});
const [serverError, setServerError] = useState("");
const [fieldErrors, setFieldErrors] = useState({});
const [success, setSuccess] = useState("");
const [submitting, setSubmitting] = useState(false);
const handleChange = (e) => {
const { name, value } = e.target;
setForm((prev) => ({ ...prev, [name]: value }));
};
const handlePhoto = async (e) => {
const file = e.target.files?.[0];
if (!file) return;
try {
const base64 = await fileToBase64(file);
setForm((prev) => ({ ...prev, photo: base64 }));
} catch {
setServerError("Failed to read photo file");
}
};
const handleSubmit = async (e) => {
e.preventDefault();
setServerError("");
setFieldErrors({});
setSuccess("");
setSubmitting(true);
try {
const payload = {
name: form.name,
username: form.username,
email: form.email,
password: form.password,
confirm_password: form.confirm_password,
date_birth: form.date_birth,
photo: form.photo,
};
const response = await api.put("/account", payload);
setSuccess(response.data.message || "Account updated successfully");
setForm((prev) => ({ ...prev, password: "", confirm_password: "" }));
if (onSaved) onSaved(response.data);
} catch (err) {
const data = err.response?.data;
if (data?.fields) {
setFieldErrors(data.fields);
}
setServerError(data?.error || data?.message || "Unexpected error");
} finally {
setSubmitting(false);
}
};
return (
<div className="edit-account">
<h2>Edit account</h2>
<form onSubmit={handleSubmit}>
<label>
Name
<input name="name" value={form.name} onChange={handleChange} required />
</label>
{fieldErrors.name && <p className="field-error">{fieldErrors.name}</p>}
<label>
Username
<input name="username" value={form.username} onChange={handleChange} required />
</label>
{fieldErrors.username && <p className="field-error">{fieldErrors.username}</p>}
<label>
Email
<input type="email" name="email" value={form.email} onChange={handleChange} required />
</label>
{fieldErrors.email && <p className="field-error">{fieldErrors.email}</p>}
<label>
Password
<input type="password" name="password" value={form.password} onChange={handleChange}
required />
</label>
{fieldErrors.password && <p className="field-error">{fieldErrors.password}</p>}
<label>
Confirm password
<input
type="password"
name="confirm_password"
value={form.confirm_password}
onChange={handleChange}
required
/>
</label>
{fieldErrors.confirm_password && (
<p className="field-error">{fieldErrors.confirm_password}</p>
)}
<label>
Date of birth
<input
type="date"
name="date_birth"
value={form.date_birth}
onChange={handleChange}
required
/>
</label>
{fieldErrors.date_birth && <p className="field-error">{fieldErrors.date_birth}</p>}
<label>
Photo
<input type="file" accept="image/*" onChange={handlePhoto} />
</label>
{form.photo && (
<img src={form.photo} alt="Preview" style={{ maxWidth: 120, marginTop: 8 }} />
)}
{fieldErrors.photo && <p className="field-error">{fieldErrors.photo}</p>}
{serverError && <p className="server-error">{serverError}</p>}
{success && <p className="success">{success}</p>}
<button type="submit" disabled={submitting}>
{submitting ? "Saving..." : "Save changes"}
</button>
</form>
</div>
);
}
