import { useState } from "react";
import { api, errorText } from "./api";

export default function LoginEmail() {
  const [form, setForm] = useState({ email: "", password: "" });
  const [message, setMessage] = useState("");
  const change = (e) => setForm({ ...form, [e.target.name]: e.target.value });

  const submit = async (e) => {
    e.preventDefault();
    try {
      const { data } = await api.post("/auth/login", { email: form.email, password: form.password });
      sessionStorage.setItem("token", data.token);
      setMessage(data.message);
    } catch (error) {
      setMessage(errorText(error));
    }
  };

  return (
    <form onSubmit={submit} noValidate>
      <input name="email" type="email" value={form.email} onChange={change} aria-label="email" />
      <input name="password" type="password" value={form.password} onChange={change} aria-label="password" />
      <button type="submit">Log in</button>
      <p role="status">{message}</p>
    </form>
  );
}
