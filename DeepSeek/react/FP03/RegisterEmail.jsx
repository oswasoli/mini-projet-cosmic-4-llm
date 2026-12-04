import { useState } from "react";
import { registerUser } from "./api";
const INITIAL = {
name: "",
username: "",
email: "",
password: "",
confirm_password: "",
date_birth: "",
photo: null,
};
export default function RegisterEmail() {
const [form, setForm] = useState(INITIAL);
const [createdEmail, setCreatedEmail] = useState(null);
const [error, setError] = useState("");
const [loading, setLoading] = useState(false);
const handleChange = (e) => {
const { name, value, files } = e.target;
setForm((prev) => ({
...prev,
[name]: files ? files[0] : value,
}));
};
const handleSubmit = async (e) => {
e.preventDefault();
setError("");
setCreatedEmail(null);
setLoading(true);
// Multipart so the photo goes along with the fields.
const data = new FormData();
Object.entries(form).forEach(([k, v]) => {
if (v !== null && v !== "") data.append(k, v);
});
try {
const res = await registerUser(data);
setCreatedEmail(res.data.email);
setForm(INITIAL);
} catch (err) {
const serverMsg =
err?.response?.data?.error ||
err?.response?.data?.message ||
err.message ||
"Registration failed. Please try again.";
setError(serverMsg);
} finally {
setLoading(false);
}
};
return (
<div className="register-container">
<h2>Create account</h2>
{createdEmail && (
<p className="success" role="status">
Account created for <strong>{createdEmail}</strong>.
</p>
)}
{error && (
<p className="error" role="alert">
{error}
</p>
)}
<form onSubmit={handleSubmit} noValidate>
<input name="name" placeholder="Full name"
value={form.name} onChange={handleChange} required />
<input name="username" placeholder="Username"
value={form.username} onChange={handleChange} required />
<input name="email" type="email" placeholder="Email"
value={form.email} onChange={handleChange} required />
<input name="password" type="password" placeholder="Password"
value={form.password} onChange={handleChange} required />
<input name="confirm_password" type="password" placeholder="Confirm password"
value={form.confirm_password} onChange={handleChange} required />
<input name="date_birth" type="date"
value={form.date_birth} onChange={handleChange} required />
<input name="photo" type="file" accept="image/png,image/jpeg"
onChange={handleChange} />
<button type="submit" disabled={loading}>
{loading ? "Registering…" : "Register"}
</button>
</form>
</div>
);
}
