import React, { useCallback, useState } from "react";
import api from "./api";
async function getExternalToken() {
// Provider SDK integration point. Returns the external token string.
if (typeof window !== "undefined" && window.externalProvider) {
return window.externalProvider.getToken();
}
throw new Error("External provider unavailable.");
}
const initialForm = {
birthDate: "",
photo: null,
};
export default function ExternalRegister() {
const [form, setForm] = useState(initialForm);
const [loading, setLoading] = useState(false);
const [message, setMessage] = useState("");
const [error, setError] = useState("");
const onChange = useCallback((event) => {
const { name, value, files } = event.target;
setForm((prev) => ({
...prev,
[name]: files ? files[0] : value,
}));
}, []);
const onSubmit = useCallback(
async (event) => {
event.preventDefault();
setMessage("");
setError("");
if (!form.birthDate) {
setError("Missing or invalid birth date.");
return;
}
if (!form.photo) {
setError("Missing photo.");
return;
}
setLoading(true);
try {
const externalToken = await getExternalToken();
const body = new FormData();
body.append("external_token", externalToken);
body.append("date_birth", form.birthDate);
body.append("photo", form.photo);
const response = await api.post("/auth/external/register", body, {
headers: { "Content-Type": "multipart/form-data" },
});
setMessage(response.data.message || "Registration successful.");
setForm(initialForm);
} catch (err) {
const serverError =
err.response?.data?.error ||
err.response?.data?.message ||
"Unexpected server error.";
setError(serverError);
} finally {
setLoading(false);
}
},
[form]
);
return (
<form onSubmit={onSubmit}>
<h2>Register with external app</h2>
<label htmlFor="birthDate">Birth date</label>
<input
id="birthDate"
name="birthDate"
type="date"
value={form.birthDate}
onChange={onChange}
required
/>
<label htmlFor="photo">Photo</label>
<input
id="photo"
name="photo"
type="file"
accept=".png,.jpg,.jpeg,.gif"
onChange={onChange}
required
/>
<button type="submit" disabled={loading}>
{loading ? "Submitting..." : "Register"}
</button>
{message && <p role="status">{message}</p>}
{error && <p role="alert">{error}</p>}
</form>
);
}
